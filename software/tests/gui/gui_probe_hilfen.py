"""Hilfen der Tests der Anregungsleiste (M10): Sitzungsattrappe mit Probe-Befehlen (Qt-frei)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from gui_einstellungen_hilfen import JETZT, EinstellungenAttrappe
from gui_hilfen import GENERATOR_AUS

from ldv_automation.ablauf.anregung import AnregungsAuftrag, StoppErgebnis
from ldv_automation.ablauf.geraetestand import GeraeteStand
from ldv_automation.ablauf.probe import (
    PHASE_AUS,
    ProbeMoeglich,
    ProbeStatus,
    ProbeVoraussetzungen,
    probe_moeglich,
)
from ldv_automation.geraet.schnittstelle import AussteuerungsLesung


def voraussetzungen(**aus: Any) -> ProbeVoraussetzungen:
    """Alle Bedingungen erfüllt, einzelne überschreibbar (reale Fachfunktion)."""
    werte: dict[str, Any] = {
        "einstellungen_gesetzt": True,
        "messpunkt_gesetzt": True,
        "verbunden": True,
        "ruhe": True,
        "betriebssperre_gehalten": True,
    }
    werte.update(aus)
    return ProbeVoraussetzungen(**werte)


def moeglich(**aus: Any) -> ProbeMoeglich:
    """Ergebnis der echten ``probe_moeglich``-Funktion."""
    return probe_moeglich(voraussetzungen(**aus))


def stopp_ok() -> StoppErgebnis:
    """Bestätigter Stopp (Generator als aus gelesen)."""
    return StoppErgebnis(ok=True, stop_gesendet=True, generator_aus_gelesen=True, gestoppt=True)


class ProbeAttrappe(EinstellungenAttrappe):
    """Einstellungsattrappe plus ``ProbeSteuerung``; Phasen setzt der Test mit :meth:`phase`."""

    def __init__(self, *a: object, **kw: object) -> None:
        super().__init__(*a, **kw)
        self.werte["generator.amplitude_v"] = 0.1
        self.werte["generator.offset_v"] = 0.0
        self.pnr = 0
        self.auftraege: list[AnregungsAuftrag] = []
        self.grenzen: list[float | None] = []
        self.beim_stopp: dict[str, Any] | None = None
        self.setze(
            geraete_stand=GeraeteStand(
                messpunkte=3, generator=GENERATOR_AUS, quelle="Test", zeit=JETZT
            ),
            probe_moeglich=moeglich(),
        )

    def phase(self, phase: str = PHASE_AUS, *, aktiv: bool | None = None, **felder: Any) -> None:
        """Setzt Probe-Phase und passende Felder des Zustandsbilds."""
        pf = {k: v for k, v in felder.items() if k in ProbeStatus.__dataclass_fields__}
        rest = {k: v for k, v in felder.items() if k not in pf}
        probe = replace(self.bild.probe, phase=phase, **pf)
        if aktiv is None:
            aktiv = phase in ("vorbereitet", "ausgabe", "stoppend")
        self.setze(probe=probe, probe_aktiv=aktiv, **rest)

    def aussteuerung(self, *pegel: float | None) -> None:
        """Setzt die Aussteuerungslesung der Probe."""
        probe = replace(self.bild.probe, aussteuerung=AussteuerungsLesung(pegel_prozent=pegel))
        self.setze(probe=probe)

    # ProbeSteuerung
    def setze_probe_messpunkt(self, nummer: int | None) -> None:
        self._befehl("setze_probe_messpunkt", nummer)
        self.setze(probe_messpunkt=nummer)

    def probe_start(self, auftrag: AnregungsAuftrag, *, amplitude_max_v: float | None) -> int:
        self.pnr += 1
        self.auftraege.append(auftrag)
        self.grenzen.append(amplitude_max_v)
        self._befehl("probe_start", auftrag)
        return self.pnr

    def probe_stopp(self) -> int:
        self.pnr += 1
        self._befehl("probe_stopp")
        if self.beim_stopp is not None:
            self.phase(**self.beim_stopp, probe_befehle_fertig=self.pnr)
        return self.pnr


__all__ = ["ProbeAttrappe", "moeglich", "stopp_ok", "voraussetzungen"]
