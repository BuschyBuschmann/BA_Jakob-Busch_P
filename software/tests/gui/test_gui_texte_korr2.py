"""KORR-GUI-2: Texte der Oberfläche stimmen mit den Fristen und Zuständen des Ablaufs überein."""

from __future__ import annotations

import inspect

from ldv_automation.ablauf.anregung import Anregung
from ldv_automation.ablauf.probe import ProbeVoraussetzungen, probe_moeglich
from ldv_automation.gui.anregungsleiste import TEXT_STOPPE


def test_stopptext_nennt_die_frist_der_anregung() -> None:
    """„bis zu 3 s“ war falsch: ``Anregung.stop_frist_s`` ist 10 s."""
    frist = inspect.signature(Anregung.__init__).parameters["stop_frist_s"].default
    assert f"bis zu {frist:g} s" in TEXT_STOPPE


def test_probe_moeglich_prueft_fuenf_bedingungen() -> None:
    """Der Docstring nennt fünf Bedingungen: ebenso viele Felder, ebenso viele Gründe."""
    felder = inspect.signature(ProbeVoraussetzungen).parameters
    assert len(felder) == 5
    nichts = ProbeVoraussetzungen(
        einstellungen_gesetzt=False,
        messpunkt_gesetzt=False,
        verbunden=False,
        ruhe=False,
        betriebssperre_gehalten=False,
    )
    assert len(probe_moeglich(nichts).gruende) == 5
    assert "fünf Bedingungen" in (probe_moeglich.__doc__ or "") + (
        ProbeVoraussetzungen.__doc__ or ""
    ) or "fünf Bedingungen" in inspect.getsource(probe_moeglich)
