"""A5-3 über den echten COM-Adapter: Anregung im Messweg des Skripts gegen das Fake-COM.

Weg: Skript -> Sitzung -> Steuerung -> ``PsvComGeraet`` -> Whitelist-Proxy -> Fake. Geprüft wird,
dass die Richtlinie jeden Schritt des Messwegs zulässt und das Gerät am Ende aus ist. Das Fake ist
**kein** Beleg für das Verhalten der PSV.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fake_psv_com import FakeBindung, FakeComError, FakePsv, Welt, baue_psv

from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.geraet.com.konstanten import AcqState
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import GeraetUnklar, SkriptFreigabe, SkriptSitzung, an
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

SAUBER = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=False, quelle="test")
# Testwerte, keine Vorgaben für das Gerät
ANREGUNG = {"generator.amplitude_v": 2.0, "generator.offset_v": 0.0}
FREI = SkriptFreigabe(aufbau_geprueft=True, anregung_erlaubt=True, anregung_amplitude_max_v=5.0)


class Fabrik:
    def __init__(self, wurzel: Path) -> None:
        self.wurzel = wurzel
        self.fakes: list[FakePsv] = []
        self.geraete: list[PsvComGeraet] = []
        self.anlauf_polls: int | None = 0
        self.fake_werte: dict[str, object] = {}

    def __call__(self, art: Betriebsart) -> Messgeraet:
        fake = baue_psv(Welt())
        fake.echte_dateien = True
        fake.anlauf_polls = self.anlauf_polls
        for name, wert in self.fake_werte.items():
            setattr(fake, name, wert)
        geraet = PsvComGeraet(
            FakeBindung(fake),
            ComKonfiguration(
                betriebsart=ComBetriebsart[art.name],
                messdaten_wurzel=str(self.wurzel),
                existiert=os.path.lexists,
            ),
        )
        self.fakes.append(fake)
        self.geraete.append(geraet)
        return geraet


def _huelle(tmp_path: Path, anlauf_polls: int | None = 0) -> tuple[SkriptSitzung, Fabrik]:
    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    skript = tmp_path / "s.py"
    skript.write_text("# Test\n", encoding="utf-8")
    fabrik = Fabrik(wurzel)
    fabrik.anlauf_polls = anlauf_polls
    uhr = Testuhr()
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=Betriebsart.MESSEN,
        messen_start=True,
        uhr=uhr,
        build_info=SAUBER,
        messdaten_wurzel=wurzel,
        betriebssperre=Betriebssperre(tmp_path / "sperre.json", ART_SKRIPT, str(skript)),
    )
    return an(sitzung, synchron=True, simulator=False, uhr=uhr, skript_pfad=skript), fabrik


def _messung(s: SkriptSitzung, tmp_path: Path) -> None:
    datei = tmp_path / "platte.set"
    datei.write_bytes(b"SET")
    s.messung("M1", datei, parameter=dict(ANREGUNG), zeitlimit_s=60.0)


def _ohne_anregung(s: SkriptSitzung, tmp_path: Path) -> None:
    datei = tmp_path / "platte.set"
    datei.write_bytes(b"SET")
    s.messung("M1", datei, zeitlimit_s=60.0)


NUR_AUFBAU = SkriptFreigabe(aufbau_geprueft=True)


@pytest.mark.parametrize("mit_anregung", [False, True], ids=["ohne", "mit_anregung"])
@pytest.mark.parametrize("art", ["com_fehler", "strg_c"])
def test_scan_ex_endet_mit_ausnahme_und_scan_bleibt_offen(
    tmp_path: Path, art: str, mit_anregung: bool
) -> None:
    """``ScanEx`` nimmt an und wirft; der Scan liefe erst nach der Frist an: Gerät unklar."""
    huelle, fabrik = _huelle(tmp_path, 200)
    fehler = FakeComError("Scan fehlgeschlagen") if art == "com_fehler" else KeyboardInterrupt()
    fabrik.fake_werte = {"nach_scan_ex": fehler}
    with huelle as s:
        (_messung if mit_anregung else _ohne_anregung)(s, tmp_path)
        with pytest.raises((GeraetUnklar, KeyboardInterrupt)):
            s.messen(freigabe=FREI if mit_anregung else NUR_AUFBAU, streng=False)
        unbestaetigt = s.sitzung.steuerung.generator_unbestaetigt
    # nach dem Block: Ohne Anregung bricht bei Strg+C erst das Aufräumen den Durchgang ab
    (protokoll,) = (tmp_path / "daten").rglob("*.jsonl")
    ereignisse = [json.loads(z) for z in protokoll.read_text(encoding="utf-8").splitlines()]
    assert DurchgangZustand.GERAET_UNKLAR.value in [e.get("nach") for e in ereignisse]
    assert unbestaetigt is mit_anregung
    ops = fabrik.fakes[-1].welt.ops()
    nach_scan = ops[_index(ops, "Acquisition.ScanEx") :]
    assert "Acquisition.Stop:call" in nach_scan
    assert ops.count("Acquisition.ScanEx:call") == 1
    if mit_anregung:
        assert "Acquisition.GeneratorsOn:get" in nach_scan


@pytest.mark.parametrize("mit_anregung", [False, True], ids=["ohne", "mit_anregung"])
def test_scan_ex_wirft_und_scan_laeuft_in_der_frist_an_wird_gestoppt(
    tmp_path: Path, mit_anregung: bool
) -> None:
    huelle, fabrik = _huelle(tmp_path, 8)
    fabrik.fake_werte = {"nach_scan_ex": FakeComError("Scan fehlgeschlagen"), "scan_polls": 1000}
    with huelle as s:
        (_messung if mit_anregung else _ohne_anregung)(s, tmp_path)
        s.messen(freigabe=FREI if mit_anregung else NUR_AUFBAU, streng=False)
        fake = fabrik.fakes[-1]
        assert fake.zustand == 0 and not fake.scan_wartet
    assert fake.welt.ops().count("Acquisition.Stop:call") == 2


def test_datei_schon_in_scan_ex_scan_erst_danach_wird_ganz_gemessen(tmp_path: Path) -> None:
    """Die Datei ist kein Scanende: Der Scan läuft 1,5 s später an und wird abgewartet."""
    huelle, fabrik = _huelle(tmp_path, 3)
    fabrik.fake_werte = {"datei_bei_scan_ex": True, "scan_polls": 20}
    with huelle as s:
        _messung(s, tmp_path)
        bericht = s.messen(freigabe=FREI)
        fake = fabrik.fakes[-1]
        assert fake.scan_rest == 0 and not fake.scan_wartet
    assert bericht.vollstaendig
    assert "Acquisition.Stop:call" not in fake.welt.ops()


def test_blockierendes_scan_ex_mit_fertiger_datei_gibt_das_stop_recht_ab(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    fabrik.fake_werte = {"scan_ex_blockiert": True}
    with huelle as s:
        _messung(s, tmp_path)
        _messung(s, tmp_path)  # die nächste Messung schreibt wieder ins Gerät
        s.messen(freigabe=FREI)
        assert not fabrik.geraete[-1]._kontext.eigene_messung_aktiv
        assert fabrik.geraete[-1].verweigerungen() == ()
    assert "Acquisition.Stop:call" not in fabrik.fakes[-1].welt.ops()


def test_scan_ex_wirft_dauerhaft_im_autofokus_kein_stop_behauptet(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path, None)
    fabrik.anlauf_polls = 10_000
    fabrik.fake_werte = {"vor_scan_zustand": int(AcqState.AUTO_FOCUS)}
    with huelle as s:
        _ohne_anregung(s, tmp_path)
        with pytest.raises(GeraetUnklar) as info:
            s.messen(freigabe=NUR_AUFBAU, streng=False)
    assert "Acquisition.Stop:call" not in fabrik.fakes[-1].welt.ops()
    fehler = info.value.bericht.lese_messprotokolle()[0]["fehler"]
    assert isinstance(fehler, dict) and "nicht gesendet" in str(fehler["text"])


def _index(ops: list[str], teil: str) -> int:
    return next(i for i, op in enumerate(ops) if op.startswith(teil))


@pytest.mark.parametrize("anlauf_polls", [0, 5], ids=["sofort", "verzoegert"])
def test_messung_mit_anregung_ueber_den_com_adapter(tmp_path: Path, anlauf_polls: int) -> None:
    huelle, fabrik = _huelle(tmp_path, anlauf_polls)
    with huelle as s:
        _messung(s, tmp_path)
        bericht = s.messen(freigabe=FREI)
        (fake, geraet) = (fabrik.fakes[-1], fabrik.geraete[-1])
        assert geraet._kontext.anregung_phase is None  # Fenster nach der Messung zu
        assert not geraet._kontext.eigene_messung_aktiv
    assert bericht.vollstaendig
    ops = fake.welt.ops()
    # erst laden, dann Amplitude, Offset und Active schreiben, dann scannen
    assert _index(ops, "Settings.Load") < _index(ops, "Generator.Amplitude:set")
    for feld in ("Amplitude", "Offset", "Active"):
        assert _index(ops, f"Generator.{feld}:set") < _index(ops, "Acquisition.ScanEx")
    assert "Acquisition.GeneratorsOn:get" in ops[_index(ops, "Acquisition.ScanEx") :]
    # nie selbst eingeschaltet, keine Dauermessung, Laser und Messpunkt unangetastet (S-41)
    assert "Acquisition.Start:call" not in ops and "Acquisition.GeneratorsOn:set" not in ops
    assert not [o for o in ops if "SetLaserOn" in o or "SetSelectedMeasPoints" in o]
    assert geraet.verweigerungen() == ()
    protokoll = bericht.lese_messprotokolle()[0]
    feld_ma = protokoll["messanregung"]
    assert isinstance(feld_ma, dict) and isinstance(feld_ma["nachlauf"], dict)
    assert feld_ma["nachlauf"]["ok"] is True
    assert feld_ma["grenze_v"] == 5.0


def test_scan_laeuft_nie_an_ueber_den_com_adapter(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path, None)
    with huelle as s:
        _messung(s, tmp_path)
        with pytest.raises(GeraetUnklar):
            s.messen(freigabe=FREI, streng=False)
    ops = fabrik.fakes[-1].welt.ops()
    assert ops.count("Acquisition.ScanEx:call") == 1
    assert "Acquisition.Stop:call" in ops[_index(ops, "Acquisition.ScanEx") :]


def test_amplitude_ueber_der_grenze_erreicht_die_com_schnittstelle_nie(tmp_path: Path) -> None:
    from ldv_automation.ablauf.freigabe import FreigabeAbgelehnt

    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        datei = tmp_path / "platte.set"
        datei.write_bytes(b"SET")
        zu_hoch = dict(ANREGUNG, **{"generator.amplitude_v": 5.5})
        s.messung("M1", datei, parameter=zu_hoch, zeitlimit_s=60.0)
        with pytest.raises(FreigabeAbgelehnt, match="Grenze"):
            s.messen(freigabe=FREI, streng=False)
    ops = [o for f in fabrik.fakes for o in f.welt.ops()]
    assert not [o for o in ops if o.startswith("Generator.") and o.endswith(":set")]
    assert "Acquisition.ScanEx:call" not in ops
