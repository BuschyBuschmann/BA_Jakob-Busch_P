"""Hilfen der Einstellungs-Tests: Attrappen für Kern, Leser und Beispielwerte (Qt-frei)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from gui_hilfen import AttrappenSitzung

from ldv_automation.ablauf.einstellungen import EinstellungsErgebnis, FeldErgebnis
from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG, GeraeteStufen

STUFEN = GeraeteStufen(
    bandbreiten_hz=(1250.0, 2500.0, 5000.0),
    linien=(200, 400, 800),
    messbereiche=("1 m/s", "5 m/s"),
    trackingfilter=("Aus", "Mittel"),
    kanal_anzahl=9,
)
JETZT = datetime(2026, 12, 8, 12, 0, 0)
_FEST: Mapping[str, object] = {
    "allgemein.modus": "Fft",
    "fft.bandbreite_hz": 5000.0,
    "fft.linien": 400,
    "fft.start_frequenz_hz": 0.0,
    "fft.end_frequenz_hz": 5000.0,
    "mittelung.anzahl": 10,
    "mittelung.typ": "Magnitude",
    "vibrometer.messbereich": "1 m/s",
    "vibrometer.trackingfilter": "Aus",
}


def beispielwerte(stufen: GeraeteStufen = STUFEN) -> dict[str, object]:
    """Ein plausibler Gesamtstand für alle lesbaren Katalogfelder (ohne Generator)."""
    werte: dict[str, object] = {}
    for spec in EINSTELLUNGSKATALOG:
        if spec.reiter == "Generator":
            continue
        schluessel = (
            [spec.schluessel_fuer(i) for i in range(1, (stufen.kanal_anzahl or 0) + 1)]
            if spec.kanalbezogen
            else [spec.schluessel]
        )
        for k in schluessel:
            if spec.schluessel in _FEST:
                wert: object = _FEST[spec.schluessel]
            elif spec.typ == "bool":
                wert = False
            elif spec.typ == "enum":
                wert = spec.werte[0].name
            elif spec.typ == "int":
                wert = int(spec.minimum or 1)
            elif spec.typ == "float":
                wert = 1.0
            elif spec.typ == "float_liste":
                wert = (1.0,)
            else:
                wert = k
            werte[k] = wert
    return werte


@dataclass(frozen=True)
class Lesung:
    """Attrappe einer Lesung (erfüllt ``LesungBild``)."""

    anfrage: int
    ok: bool = True
    meldung: str | None = None
    werte: Mapping[str, object] = field(default_factory=dict)
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)
    stufen: GeraeteStufen | None = STUFEN
    gesperrt: bool = False


def feld(schluessel: str, soll: object, ist: object, status: str = "gesetzt", **kw: object):  # type: ignore[no-untyped-def]
    """Ein ``FeldErgebnis`` des Backends."""
    return FeldErgebnis(schluessel=schluessel, soll=soll, ist=ist, status=status, **kw)  # type: ignore[arg-type]


def ergebnis(anfrage: int, felder, status: Any = "gesetzt", **kw):  # type: ignore[no-untyped-def]
    """Ein ``EinstellungsErgebnis`` mit Standardzeit."""
    return EinstellungsErgebnis(
        anfrage=anfrage,
        status=status,
        meldung=kw.pop("meldung", None),
        felder=tuple(felder),
        zeit=JETZT,
        **kw,
    )


class KernAttrappe(AttrappenSitzung):
    """Sitzungsattrappe nur mit dem Kern (``setze_geraete_einstellungen``, Ergebnis)."""

    def __init__(self, *a: object, **kw: object) -> None:
        super().__init__(*a, **kw)  # type: ignore[arg-type]
        self.nr = 0
        self.ergebnis: EinstellungsErgebnis | None = None
        self.geschrieben: list[dict[str, object]] = []

    # Kern
    def setze_geraete_einstellungen(self, soll: Mapping[str, object]) -> int:
        self.nr += 1
        self.geschrieben.append(dict(soll))
        self.werte.update(soll) if hasattr(self, "werte") else None
        self._befehl("setze_geraete_einstellungen", dict(soll))
        return self.nr

    def einstellungs_ergebnis(self) -> EinstellungsErgebnis | None:
        return self.ergebnis


class EinstellungenAttrappe(KernAttrappe):
    """Kern plus Leser (Zurücklesen, ``.set``, PSV-Dialog)."""

    def __init__(self, *a: object, **kw: object) -> None:
        super().__init__(*a, **kw)
        self.lesung: Lesung | None = None
        self.werte = beispielwerte()
        self.dialog_offen: bool | None = False
        self.antwort_lesung: Lesung | None = None
        self.gespeichert: list[Path] = []

    # Leser
    def lies_geraete_einstellungen(self) -> int:
        self.nr += 1
        vorlage = self.antwort_lesung or Lesung(0, werte=dict(self.werte))
        self.lesung = replace(vorlage, anfrage=self.nr)
        return self.nr

    def lade_set_datei(self, pfad: Path) -> int:
        self._befehl("lade_set_datei", pfad)
        return self.lies_geraete_einstellungen()

    def speichere_set_datei(self, pfad: Path, *, ueberschreiben: bool = False) -> None:
        self._befehl("speichere_set_datei", pfad)
        self.gespeichert.append(pfad)

    def einstellungs_lesung(self) -> Lesung | None:
        return self.lesung

    def psv_einstellungsdialog_offen(self) -> bool | None:
        return self.dialog_offen
