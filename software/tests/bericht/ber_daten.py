"""Synthetische Messung für die Tests von ``bericht``: Platte mit vier Moden, ohne ``.svd``-Leser.

Die Messdatei ist eine Platzhalterdatei auf der Platte (für SHA-256 und Pfade); ``lade_svd`` wird
durch :func:`ersatz_leser` ersetzt, das die Messdaten mit der Prüfsumme dieser Datei liefert.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from ldv_automation.auswertung import Annahmen, Herkunft, Messdaten, Punkte, laden
from ldv_automation.auswertung.export import sha256_datei
from ldv_automation.auswertung.laden import Dateieinstellungen, Geladen, LadeFehler, referenzen_aus

P, K, DF_HZ = 6, 800, 0.5
MODEN_HZ = (60.0, 100.0, 140.0, 180.0)  # -3-dB-Breite unter dem Prominenzfenster von 20 Linien
FORM = np.array([1.0, 0.8, -0.5, 0.2, -1.0, 0.6])
KOORDINATEN_M = np.array(
    [[0.0, 0.0, 0.0], [0.1, 0.0, 0.0], [0.2, 0.0, 0.0],
     [0.0, 0.2, 0.0], [0.1, 0.2, 0.0], [0.2, 0.2, 0.0]]
)  # fmt: skip


def mobilitaet(f_hz: np.ndarray, moden_hz: tuple[float, ...], zeta: float = 0.015) -> np.ndarray:
    """Summe der Modenanteile, Modalmasse 1 kg, in (m/s)/N (FG-02 9.4)."""
    w = 2.0 * np.pi * f_hz
    summe = np.zeros(w.shape, dtype=np.complex128)
    for fr in moden_hz:
        wr = 2.0 * np.pi * fr
        summe += 1j * w / (wr**2 - w**2 + 2j * zeta * wr * w)
    return summe


def messdaten(
    *,
    referenz: bool = True,
    moden_hz: tuple[float, ...] = MODEN_HZ,
    ref2: bool = True,
    kanaele: tuple[str, ...] = ("Vib X", "Vib Y", "Vib Z"),
) -> Messdaten:
    f = DF_HZ * np.arange(1, K + 1, dtype=np.float64)
    h0 = mobilitaet(f, moden_hz) if moden_hz else np.full(K, 1e-3 + 0j)
    ap: dict[str, np.ndarray] = {}
    cp: dict[tuple[str, str], np.ndarray] = {}
    for i, kanal in enumerate(kanaele):
        h = np.roll(FORM, i)[:, None] * h0[None, :]
        ap[kanal] = np.abs(h) ** 2 * 1.0001 + 1e-14
        if referenz:
            cp[(kanal, "Ref1")] = h.astype(np.complex128)
    if referenz:
        ap["Ref1"] = np.ones((P, K))
        if ref2:
            akz = np.broadcast_to(1j * 2 * np.pi * f * h0, (P, K)).astype(np.complex128)
            ap["Ref2"] = np.abs(akz) ** 2 * 1.0001
            cp[("Ref2", "Ref1")] = akz
    return Messdaten(
        frequenz_hz=f,
        delta_f_hz=DF_HZ,
        punkte=Punkte(
            index=np.arange(P, dtype=np.int64),
            label=np.arange(100, 100 + P, dtype=np.int64),
            koordinaten_m=KOORDINATEN_M,
        ),
        einheiten={"Vib X": "m/s", "Vib Y": "m/s", "Vib Z": "m/s", "Ref1": "N", "Ref2": "m/s²"},
        ap=ap,
        cp=cp,
        phase_gueltig=referenz,
    )


def geladen(pfad: Path, daten: Messdaten, annahmen: Annahmen | None = None) -> Geladen:
    """``Geladen`` mit Herkunft (Pfad, SHA-256) der Platzhalterdatei."""
    daten = dataclasses.replace(
        daten,
        herkunft=Herkunft(
            pfad=str(pfad), sha256=sha256_datei(pfad), dateizeit="2026-10-12T14:03:00"
        ),
    )
    return Geladen(
        messdaten=daten,
        einstellungen=Dateieinstellungen(
            bandbreite_hz=K * DF_HZ,
            linien=K,
            delta_f_hz=DF_HZ,
            abtastfrequenz_hz=2.5 * K * DF_HZ,
            mittelung=None,
            punkte=P,
            referenzen=referenzen_aus(daten),
        ),
        annahmen=annahmen or Annahmen(),
    )


def ersatz_leser(daten: Messdaten, annahmen: Annahmen | None = None) -> Callable[..., Geladen]:
    """Ersatz für ``lade_svd``; Dateien mit Inhalt ``DEFEKT`` scheitern wie eine defekte Datei."""

    def lade(pfad: str | Path, **_optionen: object) -> Geladen:
        datei = Path(pfad)
        if datei.read_bytes().startswith(b"DEFEKT"):
            raise LadeFehler(f"{datei}: keine PSV-Datei")
        return geladen(datei, daten, annahmen)

    return lade


def lege_messdatei_an(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Platzhalter in einem Ordner mit Leerzeichen und Umlaut; ``lade_svd`` liefert die Platte."""
    ordner = tmp_path / "Prüfling Ü 1"
    ordner.mkdir()
    datei = ordner / "Platte Größe_1.svd"
    datei.write_bytes(b"Platzhalter 1")
    monkeypatch.setattr(laden, "lade_svd", ersatz_leser(messdaten()))
    return datei
