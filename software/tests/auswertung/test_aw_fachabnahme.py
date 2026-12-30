"""Auflagen der Fachabnahme zu R-074/R-079: Grenze der Spitzensuche (F3), Text zu P-08 (F7)."""

from __future__ import annotations

import math

import numpy as np
import numpy.typing as npt
import pytest

from ldv_automation.auswertung import Schwellen
from ldv_automation.auswertung.plausibilitaet import p08_passivitaet
from ldv_automation.auswertung.spitzen import grenze_prominenz, suche_spitzen
from ldv_automation.auswertung.zahlentext import prozent_text
from ldv_automation.darstellung import qualitaet as dar_qualitaet

SOLL = (
    "Die Spitzensuche vergleicht jede Linie mit dem Minimum in ±20 Linien (±12,5 Hz) und "
    "verlangt den Faktor 2. Einzelne Moden mit einer −3-dB-Breite über etwa 23·Δf "  # noqa: RUF001
    "(hier 14,4 Hz) sowie flache oder dicht benachbarte Maxima können fehlen. Die Liste ist "
    "deshalb nicht vollständig."
)


def test_grenze_im_wortlaut_der_fachabnahme() -> None:
    assert grenze_prominenz(Schwellen(), 0.625) == SOLL


def test_grenze_rechnet_mit_den_eingestellten_schwellen() -> None:
    # B/Δf = 2W/√(p²-1): W = 40, p = 3 → 80/√8 = 28,28; Δf = 0,05 Hz → 1,41 Hz, ±2 Hz
    text = grenze_prominenz(Schwellen(prominenz_min=3.0, fenster_linien=40), 0.05)
    assert text is not None
    for teil in ("±40 Linien (±2 Hz)", "Faktor 3.", "etwa 28·Δf (hier 1,41 Hz)"):
        assert teil in text


@pytest.mark.parametrize("p_min", [None, 1.0, 0.5])
def test_grenze_entfaellt_ohne_wirksame_prominenz(p_min: float | None) -> None:
    schwellen = Schwellen(prominenz_min=p_min)
    assert grenze_prominenz(schwellen, 0.5) is None
    f = np.arange(1.0, 101.0, dtype=np.float64)
    assert not any("nicht vollständig" in g for g in _grenzen(f, schwellen))


def _grenzen(f: npt.NDArray[np.float64], schwellen: Schwellen) -> tuple[str, ...]:
    y = 1.0 / np.sqrt((f - 50.0) ** 2 + 1.0)
    return suche_spitzen(f, y, schwellen=schwellen).grenzen


def test_grenze_steht_im_ergebnis_der_suche_auch_ohne_spitze() -> None:
    f = 0.625 * np.arange(1, 201, dtype=np.float64)
    ergebnis = suche_spitzen(f, np.ones(200), delta_f_hz=0.625)
    assert ergebnis.spitzen == () and SOLL in ergebnis.grenzen
    assert not any("(nan" in g or "hier nan" in g for g in suche_spitzen(f[:2], np.ones(2)).grenzen)


def test_grenzbreite_stimmt_mit_der_suche_ueberein() -> None:
    """Einmassenschwinger: Unter 23·Δf wird die Mode gefunden, deutlich darüber nicht."""
    df = 0.5
    f = df * np.arange(1, 4001, dtype=np.float64)
    for breite_hz, gefunden in ((11.0, True), (12.5, False)):  # Grenze 23,09·0,5 = 11,5 Hz
        z = breite_hz / (2 * 500.0)
        r = f / 500.0
        y = r / np.hypot(1 - r**2, 2 * z * r)
        assert bool(suche_spitzen(f, y).spitzen) is gefunden


@pytest.mark.parametrize(
    ("n_positiv", "status", "soll"),
    [
        (69, "warnung", "Vorzeichen einer Referenz vermutlich gedreht: Re{Y} ≥ 0 an 0,03 % von "
         "214980 Werten (Punkte × Linien)"),  # noqa: RUF001
        (107490, "warnung", "kein Antriebspunkt? Re{Y} ≥ 0 an 50,00 % von 214980 Werten "
         "(Punkte × Linien)"),  # noqa: RUF001
        (214980, "ok", "Re{Y} ≥ 0 an 100,00 % von 214980 Werten (Punkte × Linien)"),  # noqa: RUF001
    ],
)  # fmt: skip
def test_p08_text(n_positiv: int, status: str, soll: str) -> None:
    feld = np.full((1, 214980), -1.0 + 0j)
    feld[0, :n_positiv] = 1.0
    f = np.arange(1.0, feld.shape[1] + 1)
    erg = p08_passivitaet(f, feld, None, "mobilitaet", Schwellen())
    assert erg.status == status and erg.grund == soll


@pytest.mark.parametrize("anteil", [0.0, 1e-6, 0.000321, 0.5, 0.99999, 1.0, math.nan])
def test_prozenttext_wie_in_der_darstellung(anteil: float) -> None:
    assert prozent_text(anteil) == dar_qualitaet.prozent_text(anteil)
