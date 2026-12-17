"""Abgleich der Frequenzachse der Messdatei mit der Einstellung (R-024).

Reiner Vergleich ohne I/O und ohne Thread. Die Steuerung liest nach dem Scan über einen
injizierten Leser die FFT-Kopfdaten der Messdatei (:class:`DateiAchse`, Ist) und vergleicht sie
mit dem Soll aus dem Protokollfeld ``frequenzachse`` (R-023, aus dem Einstellungsstand vor dem
Scan). Der Abgleich ist **rein informativ**: er ändert nie Messungsstatus, Fehlerstrategie oder
Ablauf.

Vergleichsregeln (Nutzerentscheidung 2026-12-17):

- Linienzahl: exakt (``int``-Gleichheit).
- Δf: relativ, |Δf_Datei - Δf_Soll| <= rtol · Δf_Soll mit ``rtol`` aus
  ``AblaufKonfiguration.achse_rtol``
  (Standard :data:`ACHSE_RTOL_STANDARD`). Soll-Δf ist ``delta_f_berechnet_hz``
  (Bandbreite/Linien); ``delta_f_psv_hz`` (COM ``SampleResolution``, Einheit am Gerät
  unbestätigt) steht nur zur Information im Ergebnis und wird nie zum Urteil herangezogen.
- Bandbreite der Datei: nur Information, kein Urteil.

Einheiten: Δf und Bandbreite in Hz, Linienzahl dimensionslos.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

ACHSE_RTOL_STANDARD: Final = 1e-6
"""Standard-Toleranz für Δf (relativ). Gleiche Größenordnung wie die Achsenprüfung P-06 der
Auswertung; Nutzerentscheidung 2026-12-17 (O7 ohne Zahl geschlossen)."""

STATUS_GEPRUEFT: Final = "geprueft"
STATUS_ABWEICHUNG: Final = "abweichung"
STATUS_NICHT_PRUEFBAR: Final = "nicht_pruefbar"

VERMERK_GEPRUEFT: Final = "Achse geprüft"

ACHSE_HINWEIS: Final = (
    "Soll aus dem Einstellungsstand vor dem Scan (Feld frequenzachse), Ist aus dem Kopf der "
    "Messdatei (Info/DAQ_Settings_Fft/Fft). Soll-Δf ist Bandbreite/Linien; delta_f_psv_hz "
    "(COM SampleResolution, Einheit am Gerät unbestätigt) steht nur zur Information. "
    "Rein informativ, ohne Einfluss auf Status und Ablauf."
)

QUELLE_SOLL_DELTA_F: Final = "delta_f_berechnet_hz (Bandbreite/Linien)"


@dataclass(frozen=True)
class DateiAchse:
    """Frequenzachse laut Kopf der Messdatei (Ist).

    Attributes
    ----------
    linien : int
        Anzahl FFT-Linien, dimensionslos.
    delta_f_hz : float
        Frequenzauflösung in Hz.
    bandbreite_hz : float
        Bandbreite in Hz (nur Information).
    """

    linien: int
    delta_f_hz: float
    bandbreite_hz: float


@dataclass(frozen=True)
class AchsenErgebnis:
    """Ergebnis des Abgleichs; :meth:`als_dict` ist das Protokollfeld ``achsenabgleich``.

    Attributes
    ----------
    status : str
        ``geprueft``, ``abweichung`` oder ``nicht_pruefbar``.
    vermerk : str
        Text für Protokoll und Ereignis (``Achse geprüft``, Warntext oder Grund).
    soll, ist : dict or None
        Verglichene Werte (``None``, wenn nicht ermittelbar).
    abweichung_rel : float or None
        Relative Δf-Abweichung ``|Ist - Soll|/Soll``, ``None`` ohne Vergleich.
    toleranz_rel : float
        Verwendete relative Toleranz für Δf.
    """

    status: str
    vermerk: str
    soll: dict[str, object] | None
    ist: dict[str, object] | None
    abweichung_rel: float | None
    toleranz_rel: float

    def als_dict(self) -> dict[str, object]:
        """Protokollfeld ``achsenabgleich`` (JSON-fähig, Schema 4, optional)."""
        return {
            "status": self.status,
            "vermerk": self.vermerk,
            "soll": self.soll,
            "ist": self.ist,
            "abweichung_rel": self.abweichung_rel,
            "toleranz_rel": self.toleranz_rel,
            "hinweis": ACHSE_HINWEIS,
        }


def pruefe_toleranz(rtol: float) -> float:
    """Gibt ``rtol`` zurück, wenn es eine endliche Zahl >= 0 ist (kein ``bool``).

    Raises
    ------
    ValueError
        Bei ``bool``, NaN, ±Inf, negativem oder nicht numerischem Wert.
    """
    if isinstance(rtol, bool) or not isinstance(rtol, int | float):
        raise ValueError(f"achse_rtol muss eine Zahl sein, nicht {rtol!r}")
    zahl = float(rtol)
    if not math.isfinite(zahl) or zahl < 0:
        raise ValueError(f"achse_rtol muss endlich und >= 0 sein, nicht {rtol!r}")
    return zahl


def _positiv(wert: object) -> float | None:
    """``wert`` als endliche Zahl > 0 (ohne ``bool``), sonst ``None``."""
    if isinstance(wert, bool) or not isinstance(wert, int | float):
        return None
    zahl = float(wert)
    return zahl if math.isfinite(zahl) and zahl > 0 else None


def _linien(wert: object) -> int | None:
    """``wert`` als ganze Linienzahl >= 1 (ohne ``bool``), sonst ``None``."""
    if isinstance(wert, bool) or not isinstance(wert, int):
        return None
    return wert if wert >= 1 else None


def _g(zahl: float) -> str:
    return f"{zahl:.9g}"


def nicht_pruefbar(
    grund: str, rtol: float, soll: Mapping[str, object] | None = None
) -> AchsenErgebnis:
    """Ergebnis „nicht prüfbar“ mit Grund (fail-soft, wirft nicht)."""
    try:
        toleranz = pruefe_toleranz(rtol)
    except ValueError:
        toleranz = ACHSE_RTOL_STANDARD
    return AchsenErgebnis(
        status=STATUS_NICHT_PRUEFBAR,
        vermerk=f"Achse nicht prüfbar: {grund}",
        soll=_soll_dict(soll) if soll is not None else None,
        ist=None,
        abweichung_rel=None,
        toleranz_rel=toleranz,
    )


def _soll_dict(frequenzachse: Mapping[str, object]) -> dict[str, object]:
    """Soll-Werte für das Protokoll (nicht verwendbare Werte als ``None``)."""
    return {
        "linien": _linien(frequenzachse.get("linien_anzahl")),
        "delta_f_hz": _positiv(frequenzachse.get("delta_f_berechnet_hz")),
        "quelle": QUELLE_SOLL_DELTA_F,
        "delta_f_psv_hz": _positiv(frequenzachse.get("delta_f_psv_hz")),
    }


def _grund_soll(frequenzachse: Mapping[str, object], felder: list[str]) -> str:
    nicht_lesbar = frequenzachse.get("nicht_lesbar")
    teile: list[str] = []
    for feld in felder:
        grund = nicht_lesbar.get(feld) if isinstance(nicht_lesbar, Mapping) else None
        teile.append(f"{feld} ({grund})" if grund else feld)
    return "Soll nicht lesbar: " + "; ".join(teile)


def vergleiche_achse(
    frequenzachse: Mapping[str, object], ist: DateiAchse, rtol: float
) -> AchsenErgebnis:
    """Vergleicht die Achse der Datei mit dem Soll aus ``frequenzachse``.

    Parameters
    ----------
    frequenzachse : mapping
        Protokollfeld ``frequenzachse`` (:func:`~ldv_automation.protokoll.messprotokoll.
        frequenzachse_zu_dict`); gebraucht werden ``linien_anzahl`` und
        ``delta_f_berechnet_hz`` (Hz), optional ``delta_f_psv_hz`` und ``nicht_lesbar``.
    ist : DateiAchse
        Achse laut Messdatei.
    rtol : float
        Relative Toleranz für Δf (endlich, >= 0).

    Returns
    -------
    AchsenErgebnis
        ``geprueft``, ``abweichung`` (Linienzahl ungleich oder Δf außerhalb der Toleranz)
        oder ``nicht_pruefbar`` (Soll oder Ist unbrauchbar, mit Grund).

    Raises
    ------
    ValueError
        Bei unbrauchbarem ``rtol`` (Programmierfehler, kein Messdatenfall).
    """
    toleranz = pruefe_toleranz(rtol)
    soll = _soll_dict(frequenzachse)
    fehlend = [
        feld
        for feld, schluessel in (
            ("linien_anzahl", "linien"),
            ("delta_f_berechnet_hz", "delta_f_hz"),
        )
        if soll[schluessel] is None
    ]
    if fehlend:
        return nicht_pruefbar(_grund_soll(frequenzachse, fehlend), toleranz, frequenzachse)
    ist_linien = _linien(ist.linien)
    ist_df = _positiv(ist.delta_f_hz)
    if ist_linien is None or ist_df is None:
        return nicht_pruefbar(
            f"Datei liefert unbrauchbare Achse (Linien {ist.linien!r}, Δf {ist.delta_f_hz!r} Hz)",
            toleranz,
            frequenzachse,
        )
    soll_linien = soll["linien"]
    soll_df = soll["delta_f_hz"]
    assert isinstance(soll_linien, int) and isinstance(soll_df, float)
    ist_dict: dict[str, object] = {
        "linien": ist_linien,
        "delta_f_hz": ist_df,
        "bandbreite_hz": _positiv(ist.bandbreite_hz),
    }
    abweichung = abs(ist_df - soll_df) / soll_df
    if not math.isfinite(abweichung):  # z. B. Soll 1e-300, Ist 1e300: Überlauf, nicht JSON-fähig
        return nicht_pruefbar(
            f"relative Δf-Abweichung nicht endlich (Soll {_g(soll_df)} Hz, Datei {_g(ist_df)} Hz)",
            toleranz,
            frequenzachse,
        )
    befunde: list[str] = []
    if ist_linien != soll_linien:
        befunde.append(f"Linienzahl Soll {soll_linien}, Datei {ist_linien}")
    if abweichung > toleranz:
        befunde.append(
            f"Δf Soll {_g(soll_df)} Hz, Datei {_g(ist_df)} Hz "
            f"(relative Abweichung {abweichung:.3e} > {toleranz:.3e})"
        )
    if befunde:
        return AchsenErgebnis(
            STATUS_ABWEICHUNG,
            "Achse weicht von der Einstellung ab: " + "; ".join(befunde),
            soll,
            ist_dict,
            abweichung,
            toleranz,
        )
    return AchsenErgebnis(STATUS_GEPRUEFT, VERMERK_GEPRUEFT, soll, ist_dict, abweichung, toleranz)
