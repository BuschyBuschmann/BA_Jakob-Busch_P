"""Anzeigelogik der Ansicht 6 „Vergleich“ (R-075 Kennwerttabelle, R-076 MAC), Qt-frei.

Zustand, Bedienbarkeit, Eingabeprüfung, Auswahl des einen Hinweises und der Vergleich des
Eingabestempels („Ergebnis veraltet“) stehen hier; das Widget (:mod:`.vergleich_seite`) und der
Reiter zeigen nur an. Keine neue Mathematik und kein Urteil: Es gibt keine Schwelle, keine Ampel
und kein „gleich/verschieden“ (FG-05: der Nutzer entscheidet selbst).

Texte nach dem freigegebenen Design-Brief B1; Symbole nur über :func:`~.tokens.symbol`.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from ldv_automation.auswertung.vergleich import (
    HINWEIS_PHASENKONVENTION,
    WENIGE_PUNKTE,
    ZU_WENIGE_PUNKTE,
)
from ldv_automation.gui.anzeige import BandKnopf, Hinweis, Knopf
from ldv_automation.gui.tokens import symbol

if TYPE_CHECKING:
    from ldv_automation.auswertung.jobs import VergleichErgebnis
    from ldv_automation.auswertung.kennwerte import MacPaar

__all__ = [
    "AUSWAHL_MAX",
    "FAKTOR_STANDARD",
    "TEXT_ABGEBROCHEN",
    "TEXT_AUCH_BC",
    "TEXT_AUCH_BC_GESPERRT",
    "TEXT_BERECHNEN_GESPERRT_PAAR",
    "TEXT_BERECHNEN_GESPERRT_WENIGE",
    "TEXT_BILD_ANSICHT_6",
    "TEXT_FERTIG",
    "TEXT_HOECHSTENS_DREI",
    "TEXT_LEER",
    "TEXT_LEER_WENIGE",
    "TEXT_NICHT_BELEGT",
    "TEXT_QUELLEN",
    "TEXT_VERALTET",
    "WARN_N_STANDARD",
    "VergleichAnsicht",
    "VergleichZustand",
    "baue_ansicht",
    "faktor_aus_text",
    "hinweis_waehlen",
    "ist_veraltet",
    "laeuft_text",
    "paar_text",
    "paarliste",
    "quellen_text",
    "warn_n_aus_text",
]

AUSWAHL_MAX = 3
"""Höchstzahl gewählter Messungen (``kennwerte.MESSUNGEN_MAX``; die GUI erlaubt bis zu vier)."""
FAKTOR_STANDARD = "2"
"""Vorgabe des Δf_tol-Faktors (FG-05: Δf_tol = 2 · Δf)."""
WARN_N_STANDARD = "10"
"""Vorgabe der MAC-Warnschwelle in Punkten (FG-05 N3, Vorgabe nicht belegt)."""

TEXT_LEER = "Noch kein Vergleich. Wähle links zwei Messungen und starte „Berechnen“."
TEXT_LEER_WENIGE = "Zum Vergleichen mindestens zwei Messungen öffnen."
TEXT_ABGEBROCHEN = "Berechnung abgebrochen. Es liegen keine Ergebnisse vor."
TEXT_FERTIG = "Vergleich fertig"
TEXT_VERALTET = "Ergebnis veraltet, neu berechnen"
TEXT_BERECHNEN_GESPERRT_WENIGE = "Mindestens zwei Messungen wählen"
TEXT_BERECHNEN_GESPERRT_PAAR = "Kein Kanalpaar mit Referenz"
TEXT_HOECHSTENS_DREI = "Höchstens drei Messungen"
TEXT_AUCH_BC = "Auch {b} gegen {c}"
TEXT_AUCH_BC_GESPERRT = "Nur bei genau drei gewählten Messungen"
TEXT_NICHT_BELEGT = "Vorgabe, nicht belegt, einstellbar"
TEXT_QUELLEN = "Kanalpaar: {antwort} / {referenz} · Formen aus: cph · Passpunkte: keine"
TEXT_BILD_ANSICHT_6 = "In Ansicht 6 nicht verfügbar"
"""Tooltip von „Bild speichern …“ in Ansicht 6 (kein Diagramm, UI-19)."""
_TEXT_FAKTOR_FEHLER = "Bitte eine endliche Zahl ≥ 0 eingeben (z. B. 2 oder 2,5)."
_TEXT_WARN_FEHLER = "Bitte eine ganze Zahl ≥ 2 eingeben."


class VergleichZustand(Enum):
    """Zustand der Berechnung (ohne „veraltet“, das aus dem Eingabestempel folgt)."""

    LEER = "leer"
    LAEUFT = "laeuft"
    FERTIG = "fertig"
    FEHLER = "fehler"
    ABGEBROCHEN = "abgebrochen"


def faktor_aus_text(text: str) -> tuple[float | None, str]:
    """Liest den Δf_tol-Faktor (Dezimalkomma oder -punkt).

    Returns
    -------
    tuple
        ``(Wert, "")`` oder ``(None, Fehlertext)``; gültig sind endliche Zahlen ``>= 0``.
    """
    try:
        wert = float(text.strip().replace(",", "."))
    except ValueError:
        return None, _TEXT_FAKTOR_FEHLER
    if not math.isfinite(wert) or wert < 0:
        return None, _TEXT_FAKTOR_FEHLER
    return wert, ""


def warn_n_aus_text(text: str) -> tuple[int | None, str]:
    """Liest die MAC-Warnschwelle (ganze Zahl ``>= 2``).

    Returns
    -------
    tuple
        ``(Wert, "")`` oder ``(None, Fehlertext)``.
    """
    roh = text.strip()
    if not re.fullmatch(r"\+?\d{1,9}", roh) or int(roh) < 2:
        return None, _TEXT_WARN_FEHLER
    return int(roh), ""


def paarliste(anzahl: int, auch_bc: bool) -> tuple[tuple[int, int], ...]:
    """Messungspaare ``(X, Y)`` als Positionen: gegen den Bezug, bei drei optional (1, 2) (N6)."""
    if anzahl < 2:
        return ()
    paare = [(0, y) for y in range(1, anzahl)]
    if anzahl == 3 and auch_bc:
        paare.append((1, 2))
    return tuple(paare)


def paar_text(namen: Sequence[str], x: int, y: int) -> str:
    """Eintrag der Paarauswahl „Paar A gegen B“."""
    return f"Paar {namen[x]} gegen {namen[y]}"


def quellen_text(paar: tuple[str, str] | None) -> str:
    """Textzeile (nur Anzeige): Kanalpaar, Quelle der Formen, Passpunkte."""
    antwort, referenz = paar if paar is not None else ("–", "–")
    return TEXT_QUELLEN.format(antwort=antwort, referenz=referenz)


def laeuft_text(sekunden: int) -> str:
    """Text der Fortschrittszeile während der Berechnung."""
    return f"Berechnung läuft … {sekunden} s"


def ist_veraltet(
    ergebnis: VergleichErgebnis | None,
    *,
    namen: Sequence[str],
    shas: Sequence[str | None],
    paar: tuple[str, str] | None,
    faktor: float | None,
    warn_n: int | None,
    paare: Sequence[tuple[int, int]],
    ks: tuple[int | None, bool] | None = None,
) -> bool:
    """Prüft, ob die aktuelle Eingabe vom Stempel des Ergebnisses abweicht.

    Ungültige Eingaben (``None``) gelten als abweichend. ``ks`` ist der Schlüssel des lokalen KS
    (:func:`~ldv_automation.auswertung.lokal_ks.ks_schluessel`, ``None`` = ohne KS).
    """
    if ergebnis is None:
        return False
    if (
        tuple(namen) != ergebnis.namen
        or tuple(shas) != ergebnis.sha256
        or paar != ergebnis.paar
        or warn_n != ergebnis.warn_n
        or tuple(paare) != ergebnis.paare
        or ks != ergebnis.ks
    ):
        return True
    return faktor is None or not math.isclose(
        faktor, ergebnis.df_tol_faktor, rel_tol=1e-12, abs_tol=0.0
    )


def _ohne_partner_text(p: MacPaar, namen: Sequence[str]) -> str:
    """Punkte ohne Partner je Paar und Seite, z. B. ``A/B: 2 Punkte nur in A, 1 nur in B``."""
    x, y = namen[p.index_x], namen[p.index_y]
    seiten = [(len(p.ohne_partner_x), x), (len(p.ohne_partner_y), y)]
    teile: list[str] = []
    for k, name in seiten:
        if k:
            wort = "" if teile else (" Punkt" if k == 1 else " Punkte")
            teile.append(f"{k}{wort} nur in {name}")
    return f"{x}/{y}: {', '.join(teile)}" if teile else ""


def hinweis_waehlen(ergebnis: VergleichErgebnis | None, fehlertext: str | None) -> Hinweis | None:
    """Der eine Hinweis des Bands nach Priorität (Brief B1, Abschnitt Inhalte).

    1. Fehler, 2. Phasenkonvention verschieden (N7, fail-closed; ebenso jede andere Ursache, aus
    der der Kern keinen MAC berechnet: Kanalpaar fehlt, keine gültige Phase), 3. weniger als zwei
    gemeinsame Punkte, 4. weniger gemeinsame Punkte als die Warngrenze, 5. Punkte ohne Partner.
    """
    if fehlertext is not None:
        return Hinweis(
            "v1",
            f"{symbol('fehler')} Berechnung fehlgeschlagen: {fehlertext}",
            "fehler",
            (BandKnopf("wiederholen", "Erneut versuchen", primaer=True),),
        )
    if ergebnis is None:
        return None
    warnung = symbol("warnung")
    macs = ergebnis.mac
    if any(HINWEIS_PHASENKONVENTION in p.hinweise for p in macs):
        return Hinweis(
            "v2", f"{warnung} MAC nicht berechnet: Phasenkonvention verschieden", "warn_rand"
        )
    for p in macs:
        if not p.kennzeichen and p.n_gemeinsam == 0 and p.hinweise:
            return Hinweis("v2b", f"{warnung} MAC nicht berechnet: {p.hinweise[0]}", "warn_rand")
    zu_wenig = [p.n_gemeinsam for p in macs if ZU_WENIGE_PUNKTE in p.kennzeichen]
    if zu_wenig:
        return Hinweis(
            "v3",
            f"{warnung} Zu wenige gemeinsame Punkte ({min(zu_wenig)}). MAC nicht berechnet.",
            "warn",
        )
    wenig = [p.n_gemeinsam for p in macs if WENIGE_PUNKTE in p.kennzeichen]
    if wenig:
        return Hinweis(
            "v4",
            f"{warnung} Nur {min(wenig)} gemeinsame Punkte (Warngrenze {ergebnis.warn_n}). "
            "Der MAC ist wenig aussagekräftig.",
            "warn",
        )
    teile = [t for p in macs if (t := _ohne_partner_text(p, ergebnis.namen))]
    if teile:
        return Hinweis("v5", f"{warnung} {'; '.join(teile)} (nicht im MAC)", "neutral")
    return None


@dataclass(frozen=True)
class VergleichAnsicht:
    """Alles, was das Widget zeigt (Ergebnis von :func:`baue_ansicht`).

    Attributes
    ----------
    leer_text : str
        Text statt der Tabellen, solange es kein Ergebnis gibt.
    berechnen : Knopf
        Aktivierung und Tooltip-Grund von „Berechnen“.
    abbrechen_aktiv : bool
        „Abbrechen“ (und Esc) nur während der Berechnung.
    auswahl_aktiv : bool
        Messungen und Parameter bedienbar (nicht während der Berechnung).
    fortschritt_text : str
        Text der Fortschrittszeile.
    laeuft : bool
        Unbestimmte Leiste sichtbar.
    hinweis : Hinweis or None
        Der eine Hinweis des Bands.
    veraltet : bool
        „Ergebnis veraltet, neu berechnen“ sichtbar.
    """

    leer_text: str
    berechnen: Knopf
    abbrechen_aktiv: bool
    auswahl_aktiv: bool
    fortschritt_text: str
    laeuft: bool
    hinweis: Hinweis | None
    veraltet: bool


def baue_ansicht(
    *,
    zustand: VergleichZustand,
    n_bereit: int,
    n_gewaehlt: int,
    paar_vorhanden: bool,
    faktor_fehler: str,
    warn_fehler: str,
    sekunden: int,
    ergebnis: VergleichErgebnis | None,
    fehlertext: str | None,
    veraltet: bool,
) -> VergleichAnsicht:
    """Bildet den Zustand auf die Anzeige ab (Zustandstabelle des Briefs).

    Parameters
    ----------
    zustand : VergleichZustand
        Leer, läuft, fertig, Fehler oder abgebrochen.
    n_bereit, n_gewaehlt : int
        Zahl der bereiten und der gewählten Messungen.
    paar_vorhanden : bool
        Die aktive Messung hat ein Kanalpaar mit Referenz.
    faktor_fehler, warn_fehler : str
        Fehlertext der Felder (leer = gültig).
    sekunden : int
        Laufzeit der Berechnung in ganzen Sekunden.
    ergebnis : VergleichErgebnis or None
        Letztes Ergebnis (nur bei ``FERTIG``).
    fehlertext : str or None
        Meldung des fehlgeschlagenen Jobs (nur bei ``FEHLER``).
    veraltet : bool
        Eingabe weicht vom Stempel des Ergebnisses ab.
    """
    laeuft = zustand is VergleichZustand.LAEUFT
    if laeuft:
        berechnen = Knopf(False, "Berechnung läuft")
    elif n_gewaehlt < 2:
        berechnen = Knopf(False, TEXT_BERECHNEN_GESPERRT_WENIGE)
    elif not paar_vorhanden:
        berechnen = Knopf(False, TEXT_BERECHNEN_GESPERRT_PAAR)
    elif faktor_fehler:
        berechnen = Knopf(False, faktor_fehler)
    elif warn_fehler:
        berechnen = Knopf(False, warn_fehler)
    else:
        berechnen = Knopf(True)
    if zustand is VergleichZustand.ABGEBROCHEN:
        leer = TEXT_ABGEBROCHEN
    elif zustand is VergleichZustand.LAEUFT:
        leer = laeuft_text(sekunden)
    elif n_bereit < 2:
        leer = TEXT_LEER_WENIGE
    else:
        leer = TEXT_LEER
    if laeuft:
        fortschritt = laeuft_text(sekunden)
    elif zustand is VergleichZustand.FERTIG:
        fortschritt = f"{symbol('fertig')} {TEXT_FERTIG}"
    else:
        fortschritt = ""
    mit_ergebnis = zustand is VergleichZustand.FERTIG
    return VergleichAnsicht(
        leer_text=leer,
        berechnen=berechnen,
        abbrechen_aktiv=laeuft,
        auswahl_aktiv=not laeuft,
        fortschritt_text=fortschritt,
        laeuft=laeuft,
        hinweis=hinweis_waehlen(
            ergebnis if mit_ergebnis else None,
            fehlertext if zustand is VergleichZustand.FEHLER else None,
        ),
        veraltet=veraltet and mit_ergebnis,
    )
