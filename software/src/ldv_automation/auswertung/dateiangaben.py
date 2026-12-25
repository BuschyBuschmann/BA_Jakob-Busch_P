r"""Angaben einer Messdatei, aus denen Annahmen je Datei folgen (FG-08).

Quelle: Fachgrundlage ``in_progress/fachgrundlagen/FG-08_annahmen_je_datei.md`` (vom Nutzer am
2026-12-24 freigegeben), Abschnitte 3 (Mittelung), 5 (Fenster) und 7 (Status je Datei).

Enthalten sind die Regeln ohne Dateizugriff (:func:`mittelungsregel`, :func:`gegenprobe_mittelung`,
:func:`fenster_aus_code`) und der Datensatz :class:`Dateiangaben`, den
:class:`~.annahmen.Annahmen` mitführt. Das Zusammentragen aus Leser und Messprotokoll liegt in
:mod:`~.annahmen_datei`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Literal

# --- Mittelung (FG-08 Abschnitt 3) ------------------------------------------------------------

#: Codes ``PTCAverageType`` mit Kohärenzaussage: Betrag und komplex (FG-08 3.2).
ARTEN_GEMITTELT: tuple[int, ...] = (1, 2)
#: Codes ohne Kohärenzaussage (:math:`n_d = 1`): aus, Zeit, Peak Hold (FG-08 3.2).
ARTEN_EINZELN: tuple[int, ...] = (0, 3, 4)
ART_BETRAG = 1
ART_ZEIT = 3
ART_PEAK_HOLD = 4

ART_NAMEN: Mapping[int, str] = MappingProxyType(
    {0: "aus", 1: "Betrag", 2: "komplex", 3: "Zeit", 4: "Peak Hold"}
)

SE_FAKTOR_MAX = 5
"""Größte Vervielfachung der Mittelungen durch Signal Enhancement („Best“, FG-08 3.3)."""

KOHAERENZ_EINS_ATOL = 1e-5
r"""Grenze für :math:`\gamma^2 = 1` in der Gegenprobe P-12 (FG-08 3.4, wie P-05)."""

HINWEIS_ART_UNLESBAR = "Mittelungsart nicht lesbar: n_d unbekannt, Zufallsfehler NaN"
HINWEIS_ART_UNLESBAR_EINS = (
    "Mittelungsart nicht lesbar und γ² überall 1: wie ohne Mittelung behandelt (γ² NaN, FRF)"
)
HINWEIS_ART_WIDERSPRUCH = (
    "Mittelungsfeld nicht vertrauenswürdig: laut Datei keine Blockmittelung, aber γ² weicht "
    "von 1 ab; n_d unbekannt"
)
HINWEIS_ART_ZEIT = "Mittelungsart Zeit: in einer FFT-Datei nicht zu erwarten"
HINWEIS_SE = "SE-Gewichtung nicht berücksichtigt"
HINWEIS_ZAEHLER_FEHLT = "Mittelungszahl je Punkt nicht lesbar: eingestellte Anzahl verwendet"
HINWEIS_UEBERLAPPUNG = "Blöcke korreliert, ε zu klein"
HINWEIS_BETRAG_CPH = (
    "Betragsmittelung: CP/√AP_b ist nicht das gemittelte Spektrum von PSV (CPH fehlt in der Datei)"
)

Gegenprobe = Literal["ok", "warnung", "fehler", "hinweis", "nicht_pruefbar"]


def gegenprobe_mittelung(art: int | None, abweichung: float) -> tuple[Gegenprobe, str]:
    r"""Gegenprobe der Mittelungsart mit den Daten (P-12, FG-08 3.4).

    Parameters
    ----------
    art : int or None
        ``PTCAverageType``; ``None`` = nicht lesbar.
    abweichung : float
        :math:`d = \max|\gamma^2 - 1|` über die gültigen Punkte (roh); NaN = keine Kohärenz.

    Returns
    -------
    status, grund : str
    """
    name = "nicht lesbar" if art is None else ART_NAMEN[art]
    text = f"Mittelungsart {name}, max|γ² - 1| = {abweichung:.3g} (Grenze {KOHAERENZ_EINS_ATOL:g})"
    if math.isnan(abweichung):
        return "nicht_pruefbar", f"Mittelungsart {name}; keine Kohärenz an gültigen Punkten"
    eins = abweichung <= KOHAERENZ_EINS_ATOL
    if art is None:
        return "hinweis", f"{HINWEIS_ART_UNLESBAR_EINS if eins else HINWEIS_ART_UNLESBAR}; {text}"
    if art in ARTEN_EINZELN:
        return ("ok", text) if eins else ("fehler", f"{HINWEIS_ART_WIDERSPRUCH}; {text}")
    return ("warnung", f"γ² überall 1, Mittelung prüfen; {text}") if eins else ("ok", text)


def mittelungsregel(
    art: int | None,
    n_set: int | None,
    m_je_punkt: Sequence[int] | None,
    anzahl_punkte: int,
    abweichung: float = math.nan,
    gueltig: Sequence[bool] | None = None,
) -> tuple[tuple[int | None, ...], tuple[str, ...]]:
    r"""Mittelungsanzahl :math:`n_{d,p}` je Punkt (FG-08 3.2 bis 3.4).

    Parameters
    ----------
    art, n_set : int or None
        Mittelungsart und eingestellte Anzahl aus dem Stream ``Average``.
    m_je_punkt : sequence of int or None
        Zahl der gemittelten Blöcke je Punkt (``feld_3c``, ``int32``; -1 = nicht gemessen).
    anzahl_punkte : int
        P.
    abweichung : float
        :math:`\max|\gamma^2 - 1|` der Datei (:func:`gegenprobe_mittelung`), NaN = unbekannt.
    gueltig : sequence of bool, optional
        Gültigkeit je Punkt (FG-08 4.2). Die Meldungen zählen nur gültige Punkte; ohne Angabe
        alle. ``n_d`` selbst hängt nicht davon ab.

    Returns
    -------
    n_d : tuple of int or None
        Je Punkt; ``None`` = unbekannt (Zufallsfehler NaN, γ² bleibt), 1 = ohne Aussage.
    hinweise : tuple of str
        Meldungen (unplausible, kleinere oder fehlende Zählwerte, SE).
    """
    eins = abweichung <= KOHAERENZ_EINS_ATOL  # NaN → False
    if art is None or n_set is None:
        if eins:
            return (1,) * anzahl_punkte, (HINWEIS_ART_UNLESBAR_EINS,)
        return (None,) * anzahl_punkte, (HINWEIS_ART_UNLESBAR,)
    if art in ARTEN_EINZELN:
        zeit = (HINWEIS_ART_ZEIT,) if art == ART_ZEIT else ()
        if abweichung > KOHAERENZ_EINS_ATOL:
            return (None,) * anzahl_punkte, (*zeit, HINWEIS_ART_WIDERSPRUCH)
        return (1,) * anzahl_punkte, zeit
    if m_je_punkt is None:
        return (n_set,) * anzahl_punkte, (HINWEIS_ZAEHLER_FEHLT,)
    if len(m_je_punkt) != anzahl_punkte:
        raise ValueError(f"{len(m_je_punkt)} Mittelungszahlen, erwartet {anzahl_punkte}")
    zaehlt = (True,) * anzahl_punkte if gueltig is None else tuple(gueltig)
    if len(zaehlt) != anzahl_punkte:
        raise ValueError(f"{len(zaehlt)} Gültigkeitswerte, erwartet {anzahl_punkte}")
    n_d: list[int | None] = []
    zu_gross = kleiner = unbekannt = 0
    mit_se = False
    for m, zaehle in zip(m_je_punkt, zaehlt, strict=True):
        if m <= 0:
            unbekannt += zaehle
            n_d.append(None)
        elif m > SE_FAKTOR_MAX * n_set:
            zu_gross += zaehle
            n_d.append(n_set)
        else:
            kleiner += zaehle and m < n_set
            mit_se |= zaehle and m > n_set
            n_d.append(int(m))
    hinweise: list[str] = []
    if zu_gross:
        hinweise.append(
            f"Warnung: Mittelungszahl an {zu_gross} Punkten über {SE_FAKTOR_MAX}·{n_set} "
            f"(unplausibel), dort {n_set} verwendet"
        )
    if kleiner:
        hinweise.append(f"{kleiner} Punkte mit weniger als {n_set} Mittelungen")
    if unbekannt:
        hinweise.append(f"{unbekannt} Punkte ohne Mittelungszahl: n_d unbekannt")
    if mit_se:
        hinweise.append(HINWEIS_SE)
    return tuple(n_d), tuple(hinweise)


# --- Fenster (FG-08 Abschnitt 5) --------------------------------------------------------------

FENSTER_RECHTECK = 0
FENSTER_TAPERED = 8
TAPERED_PARAMETER_BELEGT = 10
"""Einziger Parameter des Fensters Tapered Hanning mit belegtem W_RBW (FG-08 5.1)."""

FENSTER_TABELLE: Mapping[int, tuple[str, float | None]] = MappingProxyType(
    {
        0: ("Rechteck", 1.0),
        1: ("Bartlett", 4.0 / 3.0),
        2: ("Blackman-Harris", 2.00),
        3: ("Exponential", None),
        4: ("Flat Top", 3.77),
        5: ("Force", None),
        6: ("Hamming", 1.36),
        7: ("Hanning", 1.5),
        8: ("Tapered Hanning", 1.08),
    }
)
r"""Name und :math:`W_c` je ``PTCWindowFunction`` (FG-08 5.1; Theory Manual Tab. 5.1).

``None``: kein :math:`W_c`, also kein Effektivwert."""

STATUS_FENSTER_PROTOKOLL = "bestätigt (Messprotokoll)"
STATUS_FENSTER_NUTZER = "Angabe des Nutzers"
STATUS_FENSTER_UNBEKANNT = "Annahme (Fenster nicht aus der Datei lesbar)"
STATUS_FENSTER_PARAMETER = "Annahme (Fensterparameter unbekannt)"

HINWEIS_FENSTER_VERSCHIEDEN = (
    "Warnung: verschiedene Fenster von Antwort und Referenz, der Fenstereinfluss kürzt sich in "
    "H1 nicht"
)
HINWEIS_FENSTER_ZETA = (
    "Fenster unbekannt oder nicht Rechteck: Halbwertsbreite und ζ können zu groß sein "
    "(Hanning verbreitert scharfe Spitzen), nicht geprüft"
)


@dataclass(frozen=True, kw_only=True)
class Fensterangabe:
    r"""Fenster eines Kanals mit Quelle (FG-08 5.1 bis 5.3).

    Attributes
    ----------
    code : int or None
        ``PTCWindowFunction``; ``None`` = unbekannt.
    name : str
        Fenstername oder ``"unbekannt"``.
    w_rbw : float or None
        :math:`W_c \ge 1`; bei ``obergrenze`` der Ersatzwert 1. ``None``: kein Effektivwert
        definiert (Exponential, Force).
    obergrenze : bool
        ``True``: :math:`W_c` unbekannt, Bandwerte mit :math:`W = 1` sind obere Grenzen.
    status : str
        Status der Annahme M5 ``w_rbw`` mit Quelle.
    """

    code: int | None
    name: str
    w_rbw: float | None
    obergrenze: bool
    status: str

    @property
    def ist_rechteck(self) -> bool:
        """``True`` nur, wenn das Rechteckfenster aus einer Quelle bekannt ist."""
        return self.code == FENSTER_RECHTECK


FENSTER_UNBEKANNT = Fensterangabe(
    code=None, name="unbekannt", w_rbw=1.0, obergrenze=True, status=STATUS_FENSTER_UNBEKANNT
)


def fenster_aus_code(code: int, status: str, parameter: float | None = None) -> Fensterangabe:
    """Fensterangabe zu einem Code (FG-08 5.1).

    Tapered Hanning hat nur für den Parameter 10 ein belegtes W_RBW; sonst gilt der Bandwert
    wie bei unbekanntem Fenster als obere Grenze.

    Raises
    ------
    ValueError
        Bei einem Code außerhalb von :data:`FENSTER_TABELLE`.
    """
    if isinstance(code, bool) or code not in FENSTER_TABELLE:
        raise ValueError(f"unbekannter Fenstercode {code!r} (PTCWindowFunction 0 bis 8)")
    name, w = FENSTER_TABELLE[code]
    if code == FENSTER_TAPERED and parameter != TAPERED_PARAMETER_BELEGT:
        return Fensterangabe(
            code=code, name=name, w_rbw=1.0, obergrenze=True, status=STATUS_FENSTER_PARAMETER
        )
    return Fensterangabe(code=code, name=name, w_rbw=w, obergrenze=False, status=status)


# --- Datensatz --------------------------------------------------------------------------------

Achsprobe = Literal["geprueft", "nicht_pruefbar", "widerspruch"]


@dataclass(frozen=True, kw_only=True, eq=False)
class Dateiangaben:
    r"""Gelesene Angaben einer Messdatei zu M1 bis M6 (FG-08 Abschnitt 7).

    Attributes
    ----------
    mittelungsart, n_set : int or None
        ``PTCAverageType`` und eingestellte Anzahl; ``None`` = nicht lesbar.
    m_je_punkt : tuple of int or None
        ``feld_3c`` (``MeasPoint.AverageCount``) roh; ``None`` = nicht gelesen.
    punktstatus : tuple of int or None
        ``feld_04`` (``PTCScanStatus``) roh; ``None`` = nicht gelesen.
    kohaerenz_abweichung : float
        :math:`\max|\gamma^2 - 1|` über gültige Punkte und alle Paare (P-12), NaN = keine.
    achsprobe : {"geprueft", "nicht_pruefbar", "widerspruch"}
        Gegenprobe Linien, Δf und Obergrenze gegen ``BandInfo``.
    achsprobe_text : str
        Text des Lesers dazu.
    fenster : Mapping[str, Fensterangabe]
        Fenster je Kanal.
    w_dat : Mapping[str, tuple of float]
        Kleinstes und größtes :math:`W_{\mathrm{dat},c}` je Kanal über gültige Punkte (P-13).
    ueberlappung_prozent : float or None
        Aus dem Messprotokoll; ``None`` = unbekannt.
    hinweise : tuple of str
        Meldungen zur Mittelung, zum Punktstatus und zum Messprotokoll.
    """

    mittelungsart: int | None = None
    n_set: int | None = None
    m_je_punkt: tuple[int, ...] | None = None
    punktstatus: tuple[int, ...] | None = None
    kohaerenz_abweichung: float = math.nan
    achsprobe: Achsprobe = "nicht_pruefbar"
    achsprobe_text: str = ""
    fenster: Mapping[str, Fensterangabe] = field(default_factory=dict)
    w_dat: Mapping[str, tuple[float, float]] = field(default_factory=dict)
    ueberlappung_prozent: float | None = None
    hinweise: tuple[str, ...] = ()

    def fenster_von(self, kanal: str) -> Fensterangabe:
        """Fenster des Kanals; ohne Kanal nur, wenn alle Kanäle dasselbe haben."""
        if kanal in self.fenster:
            return self.fenster[kanal]
        alle = set(self.fenster.values())
        return alle.pop() if not kanal and len(alle) == 1 else FENSTER_UNBEKANNT

    @property
    def w_rbw_einheitlich(self) -> float | None:
        """W_RBW, wenn es für alle Kanäle definiert und gleich ist, sonst ``None``."""
        werte = {f.w_rbw for f in self.fenster.values()}
        return werte.pop() if len(werte) == 1 else None

    @property
    def w_rbw_gemeinsam(self) -> float:
        """Wie :attr:`w_rbw_einheitlich`, sonst der Ersatzwert 1 (Werte je Kanal gelten).

        Nur für ``Annahmen.w_rbw``; in Ausgaben :attr:`w_rbw_einheitlich` verwenden.
        """
        wert = self.w_rbw_einheitlich
        return 1.0 if wert is None else wert

    @property
    def alle_rechteck(self) -> bool:
        """``True``, wenn für jeden Kanal das Rechteckfenster bekannt ist."""
        return bool(self.fenster) and all(f.ist_rechteck for f in self.fenster.values())

    def hinweise_paar(self, antwort: str, referenz: str, cph_berechnet: bool) -> tuple[str, ...]:
        """Hinweise zur FRF eines Paars (Mittelung, Überlappung, Fenster)."""
        texte = list(self.hinweise)
        if self.ueberlappung_prozent is not None and self.ueberlappung_prozent > 0:
            texte.append(f"{HINWEIS_UEBERLAPPUNG} (Überlappung {self.ueberlappung_prozent:g} %)")
        if self.mittelungsart == ART_BETRAG and cph_berechnet:
            texte.append(HINWEIS_BETRAG_CPH)
        a, b = self.fenster_von(antwort), self.fenster_von(referenz)
        if a.code is not None and b.code is not None and a.code != b.code:
            texte.append(f"{HINWEIS_FENSTER_VERSCHIEDEN} ({a.name}/{b.name})")
        return tuple(dict.fromkeys(texte))

    def mittelung_text(self) -> str:
        """Mittelungsart und eingestellte Anzahl als Text."""
        if self.mittelungsart is None or self.n_set is None:
            return "nicht lesbar"
        name = ART_NAMEN[self.mittelungsart]
        return name if self.mittelungsart == 0 else f"{name}, Anzahl {self.n_set}"
