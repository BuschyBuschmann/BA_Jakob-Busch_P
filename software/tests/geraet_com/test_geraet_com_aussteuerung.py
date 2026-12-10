"""PL-090 M9 (R-092): ``lies_aussteuerung`` über ``GetSignalAmplitudes(())`` (nur lesend, S21)."""

from __future__ import annotations

from typing import Any

import pytest
from fake_psv_com import FakeBindung, FakePsv, Welt, baue_psv
from test_geraet_com_richtlinie import WURZEL

from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.geraet.schnittstelle import GeraeteFehler


def _adapter(roh: Any) -> tuple[PsvComGeraet, FakePsv, Welt, list[tuple[Any, ...]]]:
    welt = Welt()
    fake = baue_psv(welt)
    aufrufe: list[tuple[Any, ...]] = []

    def get_signal_amplitudes(*args: Any) -> Any:
        aufrufe.append(args)
        return roh

    fake.acq._methoden["GetSignalAmplitudes"] = get_signal_amplitudes
    geraet = PsvComGeraet(
        FakeBindung(fake),
        ComKonfiguration(
            betriebsart=ComBetriebsart.MESSEN,
            messdaten_wurzel=WURZEL,
            existiert=lambda p: p in welt.dateien,
        ),
    )
    geraet.verbinde()
    return geraet, fake, welt, aufrufe


def test_liest_alle_kanaele_mit_leerem_tupel_und_schreibt_nichts() -> None:
    g, _, welt, aufrufe = _adapter((35.0, 20, 20.5))
    vorher = list(welt.schreibende())
    lesung = g.lies_aussteuerung()
    assert aufrufe == [((),)]
    assert lesung.pegel_prozent == (35.0, 20.0, 20.5) and lesung.nicht_lesbar == {}
    assert lesung.max_prozent == 35.0 and not lesung.ueber_maximalpegel
    # einziger neuer Eintrag ist der lesende Aufruf selbst, keine Property wird geschrieben
    assert list(welt.schreibende())[len(vorher) :] == ["Acquisition.GetSignalAmplitudes:call"]


def test_wert_ueber_100_prozent_ist_ueber_maximalpegel() -> None:
    g, *_ = _adapter((101.0, 5.0))
    assert g.lies_aussteuerung().ueber_maximalpegel


@pytest.mark.parametrize("schlecht", [float("nan"), float("inf"), True, "x", None])
def test_nicht_verwendbarer_wert_steht_als_none_mit_grund(schlecht: object) -> None:
    g, *_ = _adapter((10.0, schlecht))
    lesung = g.lies_aussteuerung()
    assert lesung.pegel_prozent == (10.0, None) and "2" in lesung.nicht_lesbar
    assert lesung.max_prozent == 10.0


def test_keine_folge_ist_ein_fehler() -> None:
    g, *_ = _adapter(42.0)
    with pytest.raises(GeraeteFehler, match="statt einer Folge"):
        g.lies_aussteuerung()
