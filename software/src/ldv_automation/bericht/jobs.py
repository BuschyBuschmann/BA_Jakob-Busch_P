"""Auftrag für den Hintergrundprozess der Oberfläche (R-074).

Funktion auf Modulebene mit einfachen Argumenten (picklebar), damit sie in einem eigenen Prozess
läuft: Die Oberfläche bleibt bedienbar und der Speicher wird danach freigegeben.
"""

from __future__ import annotations

from ldv_automation.auswertung.plausibilitaet import Antriebsart

from .notebook import erzeuge_bericht

__all__ = ["bericht_job"]


def bericht_job(
    messdatei: str,
    ziel: str,
    sha256_erwartet: str | None = None,
    antriebspunkt: tuple[str, str, Antriebsart] | None = None,
) -> str:
    """Erzeugt den Bericht und gibt den Pfad zurück (Fehler wie :func:`.erzeuge_bericht`)."""
    pfad = erzeuge_bericht(
        messdatei, ziel, sha256_erwartet=sha256_erwartet, antriebspunkt=antriebspunkt
    )
    return str(pfad)
