"""Aufträge für den Hintergrundprozess der Auswertungsoberfläche (P-AUSW T1.4).

Funktionen auf Modulebene mit einfachen, ``pickle``baren Argumenten (Pfade als Text), damit sie
über :class:`ldv_automation.hintergrund.ProzessAusfuehrer` im ``spawn``-Prozess laufen. Dieses
Modul importiert weder Qt noch matplotlib (Startzeit des Prozesses, Importtest).

Zweistufiges Laden (Nutzerentscheidung F-3):

``lese_job``
    Stufe A: Leser, SHA-256, Adapter, Dateieinstellungen (:func:`~.laden.lade_svd`). Liefert
    :class:`~.laden.Geladen` (Messdaten, etwa 48 MB, in Teilen über die Pipe).
``pruef_job``
    Stufe B: liest die Datei erneut, vergleicht die SHA-256 mit der aus Stufe A und rechnet
    :func:`~.gesamt.werte_aus`. Liefert nur Prüfungen und Annahmen (etwa 0,5 MB); so muss
    keine große Datenmenge in den Prozess gesendet werden.
``export_job``
    Rechnet im Prozess neu (Pfad und Bänder) und schreibt mit :func:`~.export.exportiere`.
    Zustandslos, ohne Übertragung. Das Ziel wird vorab geprüft, damit ein vorhandenes Ziel
    sofort (nicht erst nach etwa 10 s Rechenzeit) gemeldet wird.

``vergleich_job``
    R-075/R-076 (FG-05): lädt 2 bis 3 Messungen, rechnet Kennwerttabelle und MAC-Matrizen und
    liefert :class:`VergleichErgebnis` samt Eingabestempel. Rechnet im Prozess neu (keine
    Auswertungen über die Pipe, nur das kleine Ergebnis).

Jeder Auftrag wertet mit den Annahmen **der gelesenen Datei** aus (``Geladen.annahmen``, FG-08);
im Vergleich hat jede Messung ihren eigenen Satz.

Alle Fehler (:class:`~.laden.LadeFehler` und die Ausnahmen des Kerns) erreichen die Oberfläche
als :class:`ldv_automation.hintergrund.AuftragFehler` mit dem Text der Ausnahme.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .annahmen import AnnahmeEintrag, SchwellenStufe2
from .daten import Messdaten
from .export import exportiere, pruefe_ziel
from .gesamt import werte_aus
from .kennwerte import (
    MESSUNGEN_MAX,
    KennwertEingang,
    Kennwerttabelle,
    MacPaar,
    berechne_mac_matrizen,
    erstelle_kennwerttabelle,
)
from .laden import Geladen, LadeFehler, lade_svd
from .lokal_ks import LokalesKs, ks_schluessel
from .plausibilitaet import Antriebsart, Pruefergebnis
from .qualitaet import AntriebspunktMasse, antriebspunkt_masse
from .vergleich import MAC_WARN_N

__all__ = [
    "VERGLEICH_MESSUNGEN_MIN",
    "PruefErgebnis",
    "VergleichErgebnis",
    "export_job",
    "lese_job",
    "pruef_job",
    "vergleich_job",
]

VERGLEICH_MESSUNGEN_MIN = 2
"""Kleinste Zahl Messungen eines Vergleichs (FG-05)."""


@dataclass(frozen=True, kw_only=True, eq=False)
class PruefErgebnis:
    """Ergebnis von :func:`pruef_job` (klein genug für die Pipe).

    Attributes
    ----------
    pruefungen : tuple of Pruefergebnis
        Plausibilitätsprüfungen P-01 bis P-13, nach Prüfnummer sortiert.
    annahmen : tuple of AnnahmeEintrag
        Geltende Annahmen (``Auswertung.annahmen_liste``).
    sha256 : str
        SHA-256 der geprüften Datei (gleich der aus Stufe A).
    antriebspunkt : AntriebspunktMasse or None
        Kennzahlen des Antriebspunkts (R-079, FG-09 3.2), reine Werte ohne Status; ``None`` ohne
        Antriebspunkt-Paar.
    """

    pruefungen: tuple[Pruefergebnis, ...]
    annahmen: tuple[AnnahmeEintrag, ...]
    sha256: str
    antriebspunkt: AntriebspunktMasse | None = None


def _lade_unveraendert(pfad: str, sha256_erwartet: str | None) -> Geladen:
    """Lädt die Datei und verlangt, dass sie seit Stufe A unverändert ist.

    Raises
    ------
    LadeFehler
        Beim Laden oder wenn die SHA-256 von ``sha256_erwartet`` abweicht.
    """
    geladen = lade_svd(pfad)
    herkunft = geladen.messdaten.herkunft
    assert herkunft is not None  # lade_svd setzt die Herkunft immer
    if sha256_erwartet is not None and herkunft.sha256 != sha256_erwartet:
        raise LadeFehler(
            f"{pfad}: Messdatei hat sich seit dem ersten Laden verändert "
            f"(SHA-256 {herkunft.sha256[:12]}… statt {sha256_erwartet[:12]}…)"
        )
    return geladen


def _gesamtband(daten: Messdaten) -> tuple[tuple[float, float], ...]:
    """Ein Band über die ganze Frequenzachse der Datei (Nutzerentscheidung F-1)."""
    return ((float(daten.frequenz_hz[0]), float(daten.frequenz_hz[-1])),)


def lese_job(pfad: str) -> Geladen:
    """Stufe A: Messdatei laden (Leser, SHA-256, Adapter, Dateieinstellungen).

    Parameters
    ----------
    pfad : str
        Pfad der ``.svd``-Datei.

    Raises
    ------
    LadeFehler
        Datei fehlt, ist keine gültige PSV-Datei oder verletzt den Datenvertrag.
    """
    return lade_svd(pfad)


def pruef_job(
    pfad: str,
    sha256_erwartet: str | None = None,
    antriebspunkt: tuple[str, str, Antriebsart] | None = None,
) -> PruefErgebnis:
    """Stufe B: Plausibilitätsprüfungen (etwa 8 bis 13 s) und Annahmen.

    Parameters
    ----------
    pfad : str
        Pfad der ``.svd``-Datei.
    sha256_erwartet : str, optional
        SHA-256 aus Stufe A; weicht die jetzt gelesene Datei ab, wird abgebrochen.
    antriebspunkt : tuple of str, optional
        ``(antwort, referenz, art)`` für P-08; ohne Angabe ist P-08 „nicht prüfbar“.

    Raises
    ------
    LadeFehler
        Beim Laden oder bei veränderter Datei.
    ValueError
        Wenn das Antriebspunkt-Paar kein Kreuzspektrum hat.
    """
    geladen = _lade_unveraendert(pfad, sha256_erwartet)
    auswertung = werte_aus(
        geladen.messdaten, annahmen=geladen.annahmen, antriebspunkt=antriebspunkt
    )
    herkunft = geladen.messdaten.herkunft
    assert herkunft is not None
    return PruefErgebnis(
        pruefungen=auswertung.pruefungen,
        annahmen=auswertung.annahmen_liste,
        sha256=herkunft.sha256,
        antriebspunkt=(
            antriebspunkt_masse(auswertung, antriebspunkt=antriebspunkt)
            if antriebspunkt is not None
            else None
        ),
    )


def export_job(
    pfad: str,
    basis: str,
    sha256_erwartet: str | None = None,
    baender: Sequence[tuple[float, float]] | None = None,
    ueberschreiben: bool = False,
    antriebspunkt: tuple[str, str, Antriebsart] | None = None,
) -> tuple[str, str]:
    """Rechnet die Auswertung und schreibt ``<basis>.npz`` und ``<basis>.json``.

    Parameters
    ----------
    pfad : str
        Pfad der ``.svd``-Datei.
    basis : str
        Zielpfad ohne Endung; der Ordner muss existieren.
    sha256_erwartet : str, optional
        SHA-256 aus Stufe A; weicht die Datei ab, wird abgebrochen.
    baender : sequence of tuple of float, optional
        Bandgrenzen ``(f_u, f_o)`` in Hz; ``None`` = ein Gesamtband über die Frequenzachse.
    ueberschreiben : bool
        Vorhandene Exportdateien ersetzen.
    antriebspunkt : tuple of str, optional
        Wie bei :func:`pruef_job`.

    Returns
    -------
    tuple of str
        Pfade der ``.npz``- und ``.json``-Datei.

    Raises
    ------
    FileNotFoundError
        Zielordner fehlt.
    FileExistsError
        Zieldatei existiert und ``ueberschreiben`` ist falsch (vor der Rechnung geprüft).
    LadeFehler
        Beim Laden oder bei veränderter Datei.
    """
    ziel = Path(basis)
    pruefe_ziel(ziel, ueberschreiben)  # schnell scheitern, bevor gerechnet wird
    geladen = _lade_unveraendert(pfad, sha256_erwartet)
    daten = geladen.messdaten
    auswertung = werte_aus(
        daten,
        annahmen=geladen.annahmen,
        antriebspunkt=antriebspunkt,
        baender=_gesamtband(daten) if baender is None else baender,
    )
    npz, js = exportiere(auswertung, ziel, ueberschreiben=ueberschreiben)
    return str(npz), str(js)


@dataclass(frozen=True, kw_only=True, eq=False)
class VergleichErgebnis:
    r"""Ergebnis von :func:`vergleich_job` (R-075, R-076) mit Eingabestempel.

    Der Stempel erlaubt der Oberfläche den Vergleich „Ergebnis veraltet“: Weichen Auswahl oder
    Parameter von ihm ab, gehört das Ergebnis zu einer anderen Eingabe.

    Attributes
    ----------
    tabelle : Kennwerttabelle
        Kennwerttabelle (R-075); Quelle der Frequenzen Stufe 1 (``b1=None``).
    mac : tuple of MacPaar
        MAC-Matrizen je Messungspaar (R-076), alle Tabellenzeilen, Formen aus ``"cph"``.
    namen : tuple of str
        Kurznamen der Messungen (erste = Bezug).
    sha256 : tuple of str
        SHA-256 der tatsächlich gelesenen Dateien (gleiche Reihenfolge).
    paar : tuple of str
        Kanalpaar ``(Antwort, Referenz)``.
    df_tol_faktor : float
        Faktor von :math:`\Delta f_\mathrm{tol} = \text{Faktor}\cdot\Delta f`.
    warn_n : int
        Schwelle für ``wenige_punkte`` (Punkte).
    paare : tuple of tuple of int
        Messungspaare ``(X, Y)`` als Positionen, wie gerechnet.
    ks : tuple or None
        Schlüssel des lokalen KS der Rechnung (:func:`~.lokal_ks.ks_schluessel`: Punktindex,
        umgekehrt); ``None`` = ohne lokales KS (R-070).
    """

    tabelle: Kennwerttabelle
    mac: tuple[MacPaar, ...]
    namen: tuple[str, ...]
    sha256: tuple[str, ...]
    paar: tuple[str, str]
    df_tol_faktor: float
    warn_n: int
    paare: tuple[tuple[int, int], ...]
    ks: tuple[int | None, bool] | None = None


def _pruefe_vergleich(
    pfade: Sequence[str],
    namen: Sequence[str],
    shas: Sequence[str | None],
    df_tol_faktor: float,
    warn_n: int,
    paare: Sequence[tuple[int, int]] | None,
) -> None:
    """Prüft die Eingabe von :func:`vergleich_job` vor jeder Rechnung (``ValueError``)."""
    n = len(pfade)
    if not VERGLEICH_MESSUNGEN_MIN <= n <= MESSUNGEN_MAX:
        raise ValueError(
            f"{VERGLEICH_MESSUNGEN_MIN} bis {MESSUNGEN_MAX} Messungen erwartet, gegeben: {n}"
        )
    if len(namen) != n or len(shas) != n:
        raise ValueError("Pfade, Namen und SHA-256 müssen gleich viele Einträge haben")
    if isinstance(df_tol_faktor, bool) or not math.isfinite(df_tol_faktor) or df_tol_faktor < 0:
        raise ValueError(f"Δf_tol-Faktor muss endlich und >= 0 sein: {df_tol_faktor!r}")
    if isinstance(warn_n, bool) or not isinstance(warn_n, int) or warn_n < 2:
        raise ValueError(f"MAC-Warnschwelle muss eine ganze Zahl >= 2 sein: {warn_n!r}")
    for x, y in paare or ():
        if not (0 <= x < n and 0 <= y < n and x != y):
            raise ValueError(f"ungültiges Messungspaar ({x}, {y})")


def vergleich_job(
    pfade: Sequence[str],
    namen: Sequence[str],
    shas: Sequence[str | None],
    paar: tuple[str, str],
    df_tol_faktor: float = SchwellenStufe2().df_tol_faktor,
    warn_n: int = MAC_WARN_N,
    paare: Sequence[tuple[int, int]] | None = None,
    ks: LokalesKs | None = None,
) -> VergleichErgebnis:
    """Kennwerttabelle und MAC-Matrizen für 2 bis 3 Messungen (R-075, R-076, FG-05).

    Je Messung wird die Datei unverändert gelesen und :func:`~.gesamt.werte_aus` gerechnet;
    ohne B-1 (``b1=None``), ohne Passpunkte, Formen aus ``"cph"``, alle Tabellenzeilen im MAC.
    Die Mathematik liegt unverändert in :mod:`~.kennwerte`.

    Annahme: Es ist kein Antriebspunkt nötig (Kennwerte und MAC brauchen ihn nicht);
    der Job verlangt und prüft keinen.

    Parameters
    ----------
    pfade : sequence of str
        Pfade der ``.svd``-Dateien; die erste ist der Bezug.
    namen : sequence of str
        Kurznamen (Spaltengruppen), gleiche Reihenfolge.
    shas : sequence of str or None
        SHA-256 aus Stufe A je Datei; weicht eine gelesene Datei ab, wird abgebrochen.
    paar : tuple of str
        Kanalpaar ``(Antwort, Referenz)``.
    df_tol_faktor : float
        Faktor der Frequenztoleranz (Vorgabe 2, endlich und ``>= 0``).
    warn_n : int
        Warnschwelle gemeinsamer Punkte für den MAC (ganze Zahl ``>= 2``, Vorgabe 10).
    paare : sequence of tuple of int, optional
        Messungspaare ``(X, Y)`` als Positionen; ohne Angabe die Pflichtpaare gegen den Bezug.
    ks : LokalesKs, optional
        Lokales KS (R-070, K3): die Kennwerttabelle bekommt Amplituden je lokaler Komponente.
        **Dasselbe** :math:`R` gilt für alle Messungen; MAC, Frequenzen und ζ bleiben im
        Ursprungs-KS (MAC ist bei gemeinsamem :math:`R` invariant, FG-06 3.4).

    Returns
    -------
    VergleichErgebnis
        Tabelle, MAC-Matrizen und Eingabestempel.

    Raises
    ------
    ValueError
        Bei ungültiger Eingabe (vor der Rechnung geprüft) und Fehlern des Kerns.
    LadeFehler
        Beim Laden oder bei veränderter Datei.
    """
    _pruefe_vergleich(pfade, namen, shas, df_tol_faktor, warn_n, paare)
    eingaenge: list[KennwertEingang] = []
    gelesen: list[str] = []
    for pfad, name, sha in zip(pfade, namen, shas, strict=True):
        geladen = _lade_unveraendert(pfad, sha)
        herkunft = geladen.messdaten.herkunft
        assert herkunft is not None  # lade_svd setzt die Herkunft immer
        gelesen.append(herkunft.sha256)
        eingaenge.append(
            KennwertEingang(
                name=name,
                auswertung=werte_aus(geladen.messdaten, annahmen=geladen.annahmen),
                b1=None,
            )
        )
    schwellen2 = SchwellenStufe2(df_tol_faktor=float(df_tol_faktor))
    tabelle = erstelle_kennwerttabelle(eingaenge, paar, schwellen2=schwellen2, ks=ks)
    aufgeloest = (
        tuple((int(x), int(y)) for x, y in paare)
        if paare is not None
        else tuple((0, y) for y in range(1, len(eingaenge)))
    )
    mac = berechne_mac_matrizen(
        eingaenge,
        tabelle,
        paare=aufgeloest,
        quelle="cph",
        passpunkte=None,
        schwellen2=schwellen2,
        warn_n=warn_n,
    )
    return VergleichErgebnis(
        tabelle=tabelle,
        mac=mac,
        namen=tuple(namen),
        sha256=tuple(gelesen),
        paar=paar,
        df_tol_faktor=float(df_tol_faktor),
        warn_n=warn_n,
        paare=aufgeloest,
        ks=ks_schluessel(ks),
    )
