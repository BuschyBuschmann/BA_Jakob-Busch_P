"""Daten der Zeichenfunktionen aus dem Rechenkern (P-AUSW T2).

Keine neue Mathematik: Dieses Modul **setzt zusammen**, was :mod:`ldv_automation.auswertung`
liefert (Spektren, Punktmittel, FRF, Spitzen, Schwingform), und wählt aus (Punkt oder Mittel,
Komponenten, Kanalpaar). Die Tests vergleichen die Kurven mit dem Kern (``array_equal``).

Mittelformeln (FA-AUSW F-2, RF-UI-F2a/F2d): ``|CPH|`` mit dem Betragsmittel
(``mittel_betrag``), ``√AP`` mit dem quadratischen Mittel (``mittel_quadratisch``); das
Betragsmittel von ``√AP`` wird nie gebildet. Das 3D-Mittel ist das Mittel der punktweisen
3D-Beträge (bei ``√AP`` mit dem quadratischen Mittel, also ``√(Σ_c Mittel AP_c)``) und trägt das
Kennzeichen „nicht gegen PSV geprüft“.
"""

from __future__ import annotations

import warnings
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np

from ldv_automation.auswertung.annahmen import AnnahmeEintrag, Annahmen, Schwellen
from ldv_automation.auswertung.daten import (
    BoolArray,
    ComplexArray,
    FloatArray,
    IntArray,
    Messdaten,
    bereite_paar,
)
from ldv_automation.auswertung.gesamt import (
    KOMPONENTEN_3D,
    PaarAuswertung,
    schwingform_aus,
    werte_paar_aus,
)
from ldv_automation.auswertung.lokal_ks import LokalesKs, drehe_nach_lokal
from ldv_automation.auswertung.mittel import (
    HINWEIS_MITTEL_3D,
    HINWEIS_MITTEL_3D_LEISTUNG,
    HINWEIS_MITTEL_KOHAERENT,
    HINWEIS_MITTEL_LEISTUNG,
    KENNZEICHEN_3D_MITTEL_UNGEPRUEFT,
    punktmittel_betrag,
)
from ldv_automation.auswertung.schwingform import Quelle, waehle_bezugspunkt
from ldv_automation.auswertung.spektren import (
    betrag_3d,
    betrag_3d_ap,
    spektrum_leistung,
    staple_3d,
)
from ldv_automation.auswertung.spitzen import Spitze

__all__ = [
    "BEZEICHNUNG_LEISTUNG",
    "HINWEIS_PUNKTMENGE_3D",
    "KOMPONENTEN",
    "DarstellungsFehler",
    "Ebene",
    "FrfDaten",
    "Groesse",
    "PaarCache",
    "SchwingformDaten",
    "SpektrumDaten",
    "SpektrumKurve",
    "SpitzenDaten",
    "frf_daten",
    "gesamtband",
    "groessenname",
    "kanalpaare",
    "schwingform_daten",
    "spektrum_daten",
    "spitzen_daten_frf",
    "spitzen_daten_spektrum",
    "standard_bezug",
    "verfuegbare_groessen",
    "waehle_ebene",
]

KOMPONENTEN: tuple[str, ...] = ("X", "Y", "Z", "3D")
"""Komponenten in Anzeigereihenfolge; ``"3D"`` ist der 3D-Betrag."""

Groesse = Literal["kohaerent", "leistung"]
"""Größe von Ansicht 1: ``|CPH|`` (kohärent mit einer Referenz) oder ``√AP`` (Leistungsmittel)."""

Ebene = Literal["xy", "xz", "yz"]

BEZEICHNUNG_LEISTUNG = "Leistungsmittel √AP, mit Rauschen, ohne Phase"
"""Beschriftung der Größe ``√AP`` (Nutzerentscheidung F-2)."""

GRUND_KEINE_REFERENZ = "Die Datei enthält keinen Referenzkanal für diese Komponenten."

TEXT_KS_LEISTUNG = (
    "Im lokalen KS nicht darstellbar: √AP (Leistungsmittel) ist in der Komponente nicht linear "
    "und nicht transformierbar; |CPH| mit Referenz wählen."
)
"""Meldung bei ``ks`` und Größe ``leistung`` (R-070, FG-06 3.3, fail-closed)."""

TEXT_KS_PAAR = (
    "Lokales KS: nur die Kanäle Vib X, Vib Y, Vib Z sind transformierbar (Antwort {antwort!r})."
)
HINWEIS_KS_H2_KOHAERENZ = (
    "Im lokalen KS nicht transformierbar und deshalb ohne Wert: H2 und Kohärenz γ² "
    "(nur |H1| und Phase sind in der Komponente linear)"
)

_ACHSE_VON_EBENE: dict[str, tuple[int, int]] = {"xy": (0, 1), "xz": (0, 2), "yz": (1, 2)}
_GLEICHSTAND_RTOL = 1e-9


class DarstellungsFehler(ValueError):  # noqa: N818  (fachlicher Name)
    """Die gewünschte Darstellung ist mit den Daten nicht möglich (Text für die Oberfläche)."""


def g2_ohne_mittelung(paar: PaarAuswertung, linie: int) -> BoolArray:
    r"""Punkte, deren :math:`\gamma^2` an der Linie fehlt, **weil keine Mittelung** vorliegt.

    NaN **und** :math:`n_d = 1` (FG-08 3.2): die Kohärenz ist nicht definiert und widerlegt die
    Phase nicht („nicht prüfbar“). γ² = NaN bei :math:`n_d \neq 1` (z. B. Autospektrum 0, FG-02
    6.3) ist dagegen kein Fall von „keine Mittelung“: der Punkt gilt wie bisher als unsicher
    (FG-04 A-1, Entscheid KORR-GUI-3).
    """
    return np.asarray(np.isnan(paar.frf.kohaerenz[:, linie]) & (paar.paar.n_d == 1), dtype=bool)


def groessenname(einheit: str) -> str:
    """Name der physikalischen Größe aus der Einheit der Datei (keine Umrechnung).

    ``m/s`` → „Geschwindigkeit“, ``m`` → „Weg“, ``m/s²`` → „Beschleunigung“, sonst „Größe“.
    """
    return {"m/s": "Geschwindigkeit", "m": "Weg", "m/s²": "Beschleunigung"}.get(einheit, "Größe")


def kanal_der_komponente(komponente: str) -> str:
    """Kanalname einer Komponente (``"X"`` → ``"Vib X"``)."""
    if komponente not in ("X", "Y", "Z"):
        raise DarstellungsFehler(f"Komponente {komponente!r} ist keine Einzelkomponente X, Y, Z")
    return f"Vib {komponente}"


def kanalpaare(daten: Messdaten) -> tuple[tuple[str, str], ...]:
    """Kanalpaare (Antwort, Referenz) mit Kreuzspektrum in Dateireihenfolge (Ansichten 2 und 3)."""
    return tuple(daten.cp)


def gesamtband(frequenz_hz: FloatArray) -> tuple[tuple[float, float], ...]:
    """Ein Band über die ganze Frequenzachse (Nutzerentscheidung F-1)."""
    return ((float(frequenz_hz[0]), float(frequenz_hz[-1])),)


class PaarCache:
    """Auswertung eines Kanalpaars bei Bedarf (letzte ``groesse`` Paare im Speicher).

    Dieselben Kernfunktionen wie :func:`ldv_automation.auswertung.gesamt.werte_aus`
    (``bereite_paar``, ``werte_paar_aus``); das Ergebnis ist deshalb gleich (Test:
    ``array_equal`` gegen ``werte_aus(...).paare``). Ein Paar braucht etwa 250 ms beim ersten
    Aufruf, danach keine Rechenzeit.

    Parameters
    ----------
    daten : Messdaten
        Eingangsdaten.
    annahmen, schwellen : optional
        Wie bei ``werte_aus`` (Voreinstellungen FG-02). Für eine Messdatei ``Geladen.annahmen``
        übergeben; ohne Angabe bei Daten mit ``herkunft`` gibt es eine ``UserWarning``.
    groesse : int, optional
        Anzahl der gehaltenen Paare (LRU), Voreinstellung 2.
    """

    def __init__(
        self,
        daten: Messdaten,
        *,
        annahmen: Annahmen | None = None,
        schwellen: Schwellen | None = None,
        groesse: int = 2,
    ) -> None:
        if groesse < 1:
            raise ValueError(f"groesse muss >= 1 sein: {groesse}")
        self.daten = daten
        if annahmen is None and daten.herkunft is not None:
            # Eine Messdatei hat eigene Annahmen (``Geladen.annahmen``, FG-08); die Voreinstellung
            # (n_d = 7, Rechteck) gälte ohne Bezug zur Datei und darf nicht unbemerkt greifen.
            warnings.warn(
                "PaarCache für eine Messdatei ohne Annahmen der Datei (Geladen.annahmen): "
                "Voreinstellungen n_d = 7 und Rechteckfenster gelten ohne Bezug zur Datei",
                UserWarning,
                stacklevel=2,
            )
        self.annahmen = annahmen if annahmen is not None else Annahmen()
        self.schwellen = schwellen if schwellen is not None else Schwellen()
        self._groesse = groesse
        self._paare: OrderedDict[tuple[str, str], PaarAuswertung] = OrderedDict()

    def paar(self, antwort: str, referenz: str) -> PaarAuswertung:
        """Auswertung des Paars (berechnet bei Bedarf).

        Raises
        ------
        DarstellungsFehler
            Das Paar hat kein Kreuzspektrum.
        """
        schluessel = (antwort, referenz)
        if schluessel in self._paare:
            self._paare.move_to_end(schluessel)
            return self._paare[schluessel]
        if schluessel not in self.daten.cp:
            raise DarstellungsFehler(f"Kein Kreuzspektrum für {antwort}/{referenz} in der Datei.")
        ergebnis = werte_paar_aus(
            bereite_paar(self.daten, antwort, referenz, self.annahmen),
            self.schwellen,
            self.annahmen,
        )
        self._paare[schluessel] = ergebnis
        while len(self._paare) > self._groesse:
            self._paare.popitem(last=False)
        return ergebnis

    def gespeichert(self) -> tuple[tuple[str, str], ...]:
        """Paare im Speicher (ältestes zuerst)."""
        return tuple(self._paare)

    def alle_paare(self) -> tuple[PaarAuswertung, ...]:
        """Ausgewertete Paare im Speicher (ältestes zuerst), z. B. für die Speicherangabe."""
        return tuple(self._paare.values())

    @property
    def groesse(self) -> int:
        """Anzahl der gehaltenen Paare (LRU)."""
        return self._groesse

    def setze_groesse(self, groesse: int) -> None:
        """Ändert die Zahl der gehaltenen Paare (LRU); überzählige älteste Paare entfallen.

        Die Rechnung selbst bleibt unberührt (P-AUSW2 S5: mehrere Messungen, jede Messung hält
        mindestens so viele Paare, wie ihre Serien verschiedene Paare brauchen).

        Raises
        ------
        ValueError
            ``groesse`` kleiner als 1.
        """
        if groesse < 1:
            raise ValueError(f"groesse muss >= 1 sein: {groesse}")
        self._groesse = groesse
        while len(self._paare) > self._groesse:
            self._paare.popitem(last=False)

    def gueltig(self) -> BoolArray:
        """Gültigkeit je Punkt (Annahme M6), ``(P,)``."""
        return self.annahmen.gueltig_je_punkt(self.daten.anzahl_punkte)


def _punkt_text(daten: Messdaten, punkt: int | None) -> str:
    if punkt is None:
        return "Mittel (alle Punkte)"
    if not 0 <= punkt < daten.anzahl_punkte:
        raise DarstellungsFehler(f"Punkt {punkt} existiert nicht (0 … {daten.anzahl_punkte - 1}).")
    return f"Punkt {int(daten.punkte.label[punkt])}"


# --- Ansicht 1: Spektrum ---------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True, eq=False)
class SpektrumKurve:
    """Eine Kurve von Ansicht 1.

    Attributes
    ----------
    schluessel : str
        ``"X"``, ``"Y"``, ``"Z"`` oder ``"3D"``.
    beschriftung : str
        Legendentext (das 3D-Mittel trägt „nicht gegen PSV geprüft“).
    y : numpy.ndarray
        Werte ``(K,)`` in der Einheit der Datei.
    """

    schluessel: str
    beschriftung: str
    y: FloatArray


@dataclass(frozen=True, kw_only=True, eq=False)
class SpektrumDaten:
    """Daten von Ansicht 1 (Spektrum).

    Attributes
    ----------
    frequenz_hz : numpy.ndarray
        Frequenzachse der Datei ``(K,)``.
    kurven : tuple of SpektrumKurve
        Eine Kurve je gewählter Komponente.
    einheit : str
        Einheit der Amplitude (aus der Datei).
    groesse : {"kohaerent", "leistung"}
        Dargestellte Größe.
    bezeichnung : str
        „Geschwindigkeit, kohärent mit Ref1“ bzw. „Leistungsmittel √AP, mit Rauschen, ohne Phase“.
    auswahl_text : str
        „Mittel (alle Punkte)“ bzw. „Punkt <Label>“.
    ist_mittel : bool
        ``True`` bei „Mittel“.
    referenz : str or None
        Referenzkanal (nur ``"kohaerent"``).
    hinweise : tuple of str
        Formel des Mittels und Kennzeichen (nicht im Bild; die Oberfläche zeigt sie in AD).
    mittelformel : str
        Beim Mittel Kurzform für die Legende im Bild, z. B. „Betragsmittel |CPH| über 135
        Punkte“ bzw. „Leistungsmittel √AP über 135 Punkte“ (KONVENTIONEN: Mittelformel und
        Punktzahl im Bild); leer bei einem einzelnen Punkt.
    lokal : LokalesKs or None
        Lokales KS, in dem die Kurven gelten (R-070); ``None`` im Ursprungs-KS. Die
        Schlüssel der Kurven bleiben ``"X"``, ``"Y"``, ``"Z"`` (= x', y', z'), die Beschriftung
        nennt x', y', z'.
    """

    frequenz_hz: FloatArray
    kurven: tuple[SpektrumKurve, ...]
    einheit: str
    groesse: Groesse
    bezeichnung: str
    auswahl_text: str
    ist_mittel: bool
    referenz: str | None
    hinweise: tuple[str, ...]
    mittelformel: str = ""
    lokal: LokalesKs | None = None


HINWEIS_PUNKTMENGE_3D = "3D-Mittel: je Linie nur Punkte mit endlichen Werten in X, Y und Z"
"""Regel der gemeinsamen Punktmenge bei gewähltem 3D (nur dann gilt sie für alle Kurven)."""


def _punktzahl_text(n_min: int, n_max: int) -> str:
    """Punktzahl des Mittels: eine Zahl, bei je Linie verschiedener Zahl „min … max“."""
    return str(n_max) if n_min == n_max else f"{n_min} … {n_max}"


def _komponenten_pruefen(komponenten: Sequence[str]) -> tuple[str, ...]:
    if not komponenten:
        raise DarstellungsFehler("Mindestens eine Komponente muss gewählt sein.")
    unbekannt = [c for c in komponenten if c not in KOMPONENTEN]
    if unbekannt:
        raise DarstellungsFehler(f"Unbekannte Komponenten {unbekannt}; erlaubt sind {KOMPONENTEN}.")
    return tuple(c for c in KOMPONENTEN if c in komponenten)


def _standard_referenz(daten: Messdaten, komponenten: Sequence[str]) -> str | None:
    """Erste Referenz (Dateireihenfolge), zu der alle Komponenten ein Kreuzspektrum haben."""
    kanaele = [
        kanal
        for c in ("X", "Y", "Z")
        if c in komponenten or "3D" in komponenten
        for kanal in [f"Vib {c}"]
    ]
    referenzen = dict.fromkeys(b for _a, b in daten.cp)
    for referenz in referenzen:
        if all((kanal, referenz) in daten.cp for kanal in kanaele):
            return referenz
    return None


def verfuegbare_groessen(
    daten: Messdaten, komponenten: Sequence[str] = KOMPONENTEN, referenz: str | None = None
) -> dict[Groesse, str | None]:
    """Welche Größen von Ansicht 1 möglich sind (``None`` = möglich, sonst der Grund).

    ``leistung`` (``√AP``) ist immer möglich, ``kohaerent`` (``|CPH|``) nur, wenn zu allen
    gewählten Komponenten ein Kreuzspektrum mit der Referenz existiert (RF-UI-F2b).
    """
    komponenten = _komponenten_pruefen(komponenten)
    ref = referenz if referenz is not None else _standard_referenz(daten, komponenten)
    kanaele = [f"Vib {c}" for c in ("X", "Y", "Z") if c in komponenten or "3D" in komponenten]
    if ref is None or not all((k, ref) in daten.cp for k in kanaele):
        grund = (
            "Keine Referenz in der Datei: |CPH| braucht ein Kreuzspektrum mit einer Referenz."
            if not daten.cp
            else GRUND_KEINE_REFERENZ
        )
        return {"kohaerent": grund, "leistung": None}
    return {"kohaerent": None, "leistung": None}


def _drei_paare(
    cache: PaarCache, referenz: str
) -> tuple[PaarAuswertung, PaarAuswertung, PaarAuswertung]:
    """Die Paare Vib X, Vib Y, Vib Z mit ``referenz`` (Cache auf mindestens drei Paare)."""
    if cache.groesse < len(KOMPONENTEN_3D):
        cache.setze_groesse(len(KOMPONENTEN_3D))
    x, y, z = (cache.paar(kanal, referenz) for kanal in KOMPONENTEN_3D)
    return x, y, z


def _lokale_felder(
    cache: PaarCache, referenz: str, ks: LokalesKs, einzel: Sequence[str]
) -> dict[str, ComplexArray]:
    """CPH der lokalen Komponenten x', y', z' (``"X"``, ``"Y"``, ``"Z"``) als ``(P, K)``."""
    paare = _drei_paare(cache, referenz)
    lokal = drehe_nach_lokal(staple_3d(*(p.paar.cph for p in paare)), ks, achse=1)
    return {c: lokal[:, ("X", "Y", "Z").index(c), :] for c in einzel}


def spektrum_daten(
    daten: Messdaten,
    cache: PaarCache,
    *,
    punkt: int | None,
    komponenten: Sequence[str] = KOMPONENTEN,
    groesse: Groesse = "kohaerent",
    referenz: str | None = None,
    ks: LokalesKs | None = None,
) -> SpektrumDaten:
    r"""Kurven von Ansicht 1 für einen Punkt oder das Mittel.

    Parameters
    ----------
    daten : Messdaten
        Eingangsdaten.
    cache : PaarCache
        Paarauswertungen (für ``|CPH|``).
    punkt : int or None
        0-basierter Punktindex; ``None`` = Mittel über die gültigen Punkte.
    komponenten : sequence of str
        Teilmenge von ``"X", "Y", "Z", "3D"`` (mindestens eine).
    groesse : {"kohaerent", "leistung"}
        ``|CPH|`` (Voreinstellung) oder ``√AP``.
    referenz : str, optional
        Referenzkanal für ``|CPH|``; Voreinstellung: erste Referenz der Datei, zu der alle
        gewählten Komponenten ein Kreuzspektrum haben.
    ks : LokalesKs, optional
        Lokales KS (R-070): die komplexe CPH aller drei Komponenten wird je Linie mit
        :math:`R\,D` transformiert, **danach** werden Betrag, 3D-Betrag und Punktmittel
        (Betragsmittel) gebildet. Die Kurven X, Y, Z sind dann x', y', z'. Ohne ``ks`` unverändert.

    Raises
    ------
    DarstellungsFehler
        Leere oder unbekannte Komponentenwahl, ``|CPH|`` ohne Referenz, Punkt außerhalb; mit
        ``ks`` außerdem die Größe ``leistung`` (√AP nicht transformierbar).
    """
    komponenten = _komponenten_pruefen(komponenten)
    _punkt_text(daten, punkt)  # prüft den Bereich
    einzel = [c for c in ("X", "Y", "Z") if c in komponenten or "3D" in komponenten]
    ref: str | None = None
    if ks is not None and groesse != "kohaerent":
        raise DarstellungsFehler(TEXT_KS_LEISTUNG)
    if groesse == "kohaerent":
        grund = verfuegbare_groessen(daten, komponenten, referenz)["kohaerent"]
        if grund is not None:
            raise DarstellungsFehler(grund)
        ref = referenz if referenz is not None else _standard_referenz(daten, komponenten)
        assert ref is not None
        if ks is None:
            felder: dict[str, ComplexArray] = {
                c: cache.paar(f"Vib {c}", ref).paar.cph for c in einzel
            }
        else:
            felder = _lokale_felder(cache, ref, ks, einzel)
        werte: dict[str, FloatArray | ComplexArray] = dict(felder)
        if "3D" in komponenten:
            werte["3D"] = betrag_3d(staple_3d(*(felder[c] for c in ("X", "Y", "Z"))))
    else:
        ap = {c: daten.ap[f"Vib {c}"] for c in einzel}
        werte = {c: spektrum_leistung(ap[c]) for c in einzel}
        if "3D" in komponenten:
            werte["3D"] = betrag_3d_ap(staple_3d(*(ap[c] for c in ("X", "Y", "Z"))))
    gueltig = cache.gueltig()
    if punkt is None and "3D" in komponenten:
        # Gemeinsame Punktmenge nur bei gewähltem 3D (N-1 der Fachabnahme): je Linie nur Punkte,
        # die in X, Y **und** Z endlich sind. Sonst weicht das 3D-Mittel (NaN, sobald eine
        # Komponente NaN ist) von den Komponentenmitteln ab, und die Formel √(Σ_c Mittel AP_c)
        # stimmt nicht. Ohne 3D mittelt jede Komponente über ihre eigene Punktmenge (wie PSV
        # AvgSeq); eine abgewählte Komponente verändert X, Y, Z dann nicht.
        endlich = np.ones(next(iter(werte.values())).shape, dtype=bool)
        for c in einzel:
            endlich &= np.isfinite(werte[c])
        werte = {c: np.where(endlich, feld, np.nan) for c, feld in werte.items()}
    kurven: list[SpektrumKurve] = []
    hinweise: list[str] = []
    n_je_linie: list[IntArray] = []
    for c in komponenten:
        feld = werte[c]
        if punkt is None:
            mittel = punktmittel_betrag(feld, gueltig)
            y = mittel.mittel_betrag if groesse == "kohaerent" else mittel.mittel_quadratisch
            assert y is not None
            n_je_linie.append(mittel.n_mittel)
        else:
            y = np.abs(feld[punkt]).astype(np.float64)
        name = "3D" if c == "3D" else (f"Vib {c}" if ks is None else f"{c.lower()}'")
        if c == "3D" and punkt is None:
            name = f"3D ({KENNZEICHEN_3D_MITTEL_UNGEPRUEFT})"
        kurven.append(SpektrumKurve(schluessel=c, beschriftung=name, y=y))
    mittelformel = ""
    if punkt is None:
        n_alle = np.concatenate(n_je_linie)
        n_text = _punktzahl_text(int(n_alle.min()), int(n_alle.max()))
        formel = "Betragsmittel |CPH|" if groesse == "kohaerent" else "Leistungsmittel √AP"
        mittelformel = f"{formel} über {n_text} Punkte"
        hinweise.append(
            (
                HINWEIS_MITTEL_KOHAERENT if groesse == "kohaerent" else HINWEIS_MITTEL_LEISTUNG
            ).format(n=n_text)
        )
        if "3D" in komponenten:
            hinweise.append(
                (
                    HINWEIS_MITTEL_3D if groesse == "kohaerent" else HINWEIS_MITTEL_3D_LEISTUNG
                ).format(n=n_text)
            )
            hinweise.append(HINWEIS_PUNKTMENGE_3D)
    einheit = daten.einheiten[f"Vib {einzel[0]}"]
    bezeichnung = (
        f"{groessenname(einheit)}, kohärent mit {ref}"
        if groesse == "kohaerent"
        else BEZEICHNUNG_LEISTUNG
    )
    if ks is not None:
        hinweise = [*ks.hinweise, *hinweise]  # KS nur im Stempel, nicht im Legendentitel
    return SpektrumDaten(
        frequenz_hz=daten.frequenz_hz,
        kurven=tuple(kurven),
        einheit=einheit,
        groesse=groesse,
        bezeichnung=bezeichnung,
        auswahl_text=_punkt_text(daten, punkt),
        ist_mittel=punkt is None,
        referenz=ref,
        hinweise=tuple(hinweise),
        mittelformel=mittelformel,
        lokal=ks,
    )


# --- Ansicht 2: H1/H2 und Kohärenz ------------------------------------------------------------


@dataclass(frozen=True, kw_only=True, eq=False)
class FrfDaten:
    """Daten von Ansicht 2 (Betrag, Phase, Kohärenz eines Kanalpaars).

    Attributes
    ----------
    frequenz_hz : numpy.ndarray
        Frequenzachse ``(K,)``.
    antwort, referenz : str
        Kanalpaar.
    einheit : str
        Einheit der FRF, z. B. ``(m/s)/N``.
    bezeichnung_h1 : str
        ``"H1"`` oder ``"FRF"`` (ohne Mittelung).
    betrag_h1, betrag_h2, kohaerenz : numpy.ndarray
        ``(K,)``; beim Mittel Betragsmittel bzw. arithmetisches Mittel von γ² (PSV-konform).
    phase_rad : numpy.ndarray or None
        arg H1 (= arg H2, FG-02 3.3) in rad; ``None`` beim Mittel (nicht definiert).
    ist_mittel : bool
        ``True`` bei „Mittel“.
    auswahl_text : str
        „Mittel (alle Punkte)“ bzw. „Punkt <Label>“.
    kohaerenz_min : float
        Schwelle γ²_min (Schwellen des Caches).
    punktzahl : int or None
        Beim Mittel Zahl der gemittelten Punkte (Maximum über die Linien), sonst ``None``.
    punktzahl_text : str
        Text für die Beschriftung: eine Zahl, bei je Linie verschiedener Zahl „min … max“
        (wie Ansicht 1); leer ohne Mittel.
    lokal : LokalesKs or None
        Lokales KS (R-070), in dem ``betrag_h1`` und ``phase_rad`` der Komponente ``antwort``
        (X, Y, Z = x', y', z') gelten; ``None`` im Ursprungs-KS. Dann sind ``betrag_h2`` und
        ``kohaerenz`` NaN (nicht transformierbar, siehe ``hinweise``).
    hinweise : tuple of str
        Hinweise (im lokalen KS: KS, M12 und die nicht transformierbaren Größen).
    """

    frequenz_hz: FloatArray
    antwort: str
    referenz: str
    einheit: str
    bezeichnung_h1: str
    betrag_h1: FloatArray
    betrag_h2: FloatArray
    kohaerenz: FloatArray
    phase_rad: FloatArray | None
    ist_mittel: bool
    auswahl_text: str
    kohaerenz_min: float
    punktzahl: int | None = None
    punktzahl_text: str = ""
    lokal: LokalesKs | None = None
    hinweise: tuple[str, ...] = ()


def _frf_lokal(
    cache: PaarCache, antwort: str, referenz: str, punkt: int | None, ks: LokalesKs
) -> FrfDaten:
    r"""Ansicht 2 im lokalen KS: :math:`H_1` der Komponente ``antwort`` als :math:`(R\,D\,H_1)_c`.

    Das Betragsmittel wird nach der Transformation neu gebildet (gültige Punkte, M6). H2 und
    Kohärenz sind in der lokalen Komponente nicht transformierbar und bleiben NaN.
    """
    if antwort not in KOMPONENTEN_3D:
        raise DarstellungsFehler(TEXT_KS_PAAR.format(antwort=antwort))
    pa = cache.paar(antwort, referenz)  # Kreuzspektrum prüfen, Fehlertext des Caches
    text = _punkt_text(cache.daten, punkt)
    paare = _drei_paare(cache, referenz)
    lokal = drehe_nach_lokal(staple_3d(*(p.frf.h1 for p in paare)), ks, achse=1)
    h1 = lokal[:, KOMPONENTEN_3D.index(antwort), :]
    k = pa.paar.frequenz_hz.shape[0]
    if punkt is None:
        mittel = punktmittel_betrag(h1, pa.paar.gueltig)
        betrag = mittel.mittel_betrag
        assert betrag is not None
        phase = None
        n_min, n_max = int(mittel.n_mittel.min()), int(mittel.n_mittel.max())
        punktzahl: int | None = n_max
        punktzahl_text = _punktzahl_text(n_min, n_max)
    else:
        betrag = np.abs(h1[punkt]).astype(np.float64)
        phase = np.angle(h1[punkt]).astype(np.float64)
        punktzahl = None
        punktzahl_text = ""
    leer = np.full(k, np.nan, dtype=np.float64)
    return FrfDaten(
        frequenz_hz=pa.paar.frequenz_hz,
        antwort=antwort,
        referenz=referenz,
        einheit=pa.frf.einheit,
        bezeichnung_h1=pa.frf.bezeichnung_h1,
        betrag_h1=betrag,
        betrag_h2=leer,
        kohaerenz=leer.copy(),
        phase_rad=phase,
        ist_mittel=punkt is None,
        auswahl_text=text,
        kohaerenz_min=pa.frf.kohaerenz_min,
        punktzahl=punktzahl,
        punktzahl_text=punktzahl_text,
        lokal=ks,
        hinweise=(*ks.hinweise, HINWEIS_KS_H2_KOHAERENZ),
    )


def frf_daten(
    cache: PaarCache,
    antwort: str,
    referenz: str,
    *,
    punkt: int | None,
    ks: LokalesKs | None = None,
) -> FrfDaten:
    """Kurven von Ansicht 2 für einen Punkt oder das Mittel.

    Mit ``ks`` (R-070) gelten ``betrag_h1`` und ``phase_rad`` für die lokale Komponente
    ``antwort`` (``Vib X`` = x', ``Vib Y`` = y', ``Vib Z`` = z'); ``betrag_h2`` und ``kohaerenz``
    sind dann NaN (nicht transformierbar).

    Raises
    ------
    DarstellungsFehler
        Kein Kreuzspektrum für das Paar oder Punkt außerhalb; mit ``ks`` außerdem eine Antwort
        außer Vib X, Vib Y, Vib Z.
    """
    if ks is not None:
        return _frf_lokal(cache, antwort, referenz, punkt, ks)
    pa = cache.paar(antwort, referenz)
    text = _punkt_text(cache.daten, punkt)
    frf = pa.frf
    if punkt is None:
        h1 = pa.mittel_h1.mittel_betrag
        h2 = pa.mittel_h2.mittel_betrag
        g2 = pa.mittel_kohaerenz.mittel_arithmetisch
        assert h1 is not None and h2 is not None and g2 is not None
        phase = None
    else:
        h1 = np.abs(frf.h1[punkt])
        h2 = np.abs(frf.h2[punkt])
        g2 = frf.kohaerenz[punkt]
        phase = np.angle(frf.h1[punkt]).astype(np.float64)
    return FrfDaten(
        frequenz_hz=pa.paar.frequenz_hz,
        antwort=antwort,
        referenz=referenz,
        einheit=frf.einheit,
        bezeichnung_h1=frf.bezeichnung_h1,
        betrag_h1=h1,
        betrag_h2=h2,
        kohaerenz=g2,
        phase_rad=phase,
        ist_mittel=punkt is None,
        auswahl_text=text,
        kohaerenz_min=frf.kohaerenz_min,
        punktzahl=int(pa.mittel_h1.n_mittel.max()) if punkt is None else None,
        punktzahl_text=(
            _punktzahl_text(int(pa.mittel_h1.n_mittel.min()), int(pa.mittel_h1.n_mittel.max()))
            if punkt is None
            else ""
        ),
    )


# --- Ansicht 3: Spitzen und Bänder ------------------------------------------------------------


@dataclass(frozen=True, kw_only=True, eq=False)
class SpitzenDaten:
    """Daten von Ansicht 3 (Kurve mit Spitzenmarkern und Bändern).

    Attributes
    ----------
    frequenz_hz, y : numpy.ndarray
        Kurve ``(K,)``: Betragsmittel ``|H1|`` (Grundlage der Spitzensuche) bzw. beim
        Spektrum ohne Referenz das Leistungsmittel ``√AP``.
    einheit : str
        Einheit der Kurve.
    groesse : str
        Achsengröße: ``"Betrag"`` (|H1|) oder ``"Amplitude"`` (Spektrum).
    beschriftung : str
        Legendentext der Kurve.
    spitzen : tuple of Spitze
        Alle Spitzen (nach Frequenz sortiert); leer ohne Referenz.
    baender : tuple of tuple of float
        Bänder ``(f_u, f_o)`` in Hz.
    gewaehlt : int or None
        Index der gewählten Spitze in ``spitzen``; nur sie wird beschriftet.
    hinweis : str
        Text für den Fall ohne Spitzen („Keine Spitzensuche: Referenzkanal fehlt.“ usw.).
    punktzahl : int
        Zahl der gemittelten Punkte (Maximum über die Linien).
    punktzahl_text : str
        Punktzahl in ``beschriftung``: eine Zahl, bei je Linie verschiedener Zahl „min … max“.
    """

    frequenz_hz: FloatArray
    y: FloatArray
    einheit: str
    groesse: str
    beschriftung: str
    spitzen: tuple[Spitze, ...]
    baender: tuple[tuple[float, float], ...]
    gewaehlt: int | None
    hinweis: str
    punktzahl: int
    punktzahl_text: str = ""


def spitzen_daten_frf(
    cache: PaarCache,
    antwort: str,
    referenz: str,
    *,
    baender: Sequence[tuple[float, float]] = (),
    gewaehlt: int | None = None,
) -> SpitzenDaten:
    """Betragsmittel ``|H1|`` mit den Spitzen des Kerns (Spitzensuche läuft auf dieser Kurve).

    Raises
    ------
    DarstellungsFehler
        Kein Kreuzspektrum oder ``gewaehlt`` außerhalb der Spitzenliste.
    """
    pa = cache.paar(antwort, referenz)
    spitzen = pa.spitzen.spitzen
    if gewaehlt is not None and not 0 <= gewaehlt < len(spitzen):
        raise DarstellungsFehler(f"Spitze {gewaehlt} existiert nicht (0 … {len(spitzen) - 1}).")
    y = pa.mittel_h1.mittel_betrag
    assert y is not None
    n = int(pa.mittel_h1.n_mittel.max())
    n_text = _punktzahl_text(int(pa.mittel_h1.n_mittel.min()), n)
    return SpitzenDaten(
        frequenz_hz=pa.paar.frequenz_hz,
        y=y,
        einheit=pa.frf.einheit,
        groesse="Betrag",
        beschriftung=(
            f"Betragsmittel |{pa.frf.bezeichnung_h1}| über {n_text} Punkte, {antwort}/{referenz}"
        ),
        spitzen=spitzen,
        baender=tuple((float(u), float(o)) for u, o in baender),
        gewaehlt=gewaehlt,
        hinweis="" if spitzen else "Keine Spitzen gefunden.",
        punktzahl=n,
        punktzahl_text=n_text,
    )


def spitzen_daten_spektrum(
    daten: Messdaten,
    cache: PaarCache,
    kanal: str,
    *,
    baender: Sequence[tuple[float, float]] = (),
) -> SpitzenDaten:
    """Leistungsmittel ``√AP`` eines Kanals ohne Spitzen (Datei ohne Referenz).

    Raises
    ------
    DarstellungsFehler
        Der Kanal fehlt in der Datei.
    """
    if kanal not in daten.ap:
        raise DarstellungsFehler(f"Kanal {kanal!r} fehlt in der Datei.")
    mittel = punktmittel_betrag(spektrum_leistung(daten.ap[kanal]), cache.gueltig())
    y = mittel.mittel_quadratisch
    assert y is not None
    n = int(mittel.n_mittel.max())
    n_text = _punktzahl_text(int(mittel.n_mittel.min()), n)
    return SpitzenDaten(
        frequenz_hz=daten.frequenz_hz,
        y=y,
        einheit=daten.einheiten[kanal],
        groesse="Amplitude",
        beschriftung=(
            f"Leistungsmittel √AP über {n_text} Punkte, {kanal}\n(mit Rauschen, ohne Phase)"
        ),
        spitzen=(),
        baender=tuple((float(u), float(o)) for u, o in baender),
        gewaehlt=None,
        hinweis="Keine Spitzensuche: Referenzkanal fehlt.",
        punktzahl=n,
        punktzahl_text=n_text,
    )


# --- Ansicht 4: Schwingform -------------------------------------------------------------------


def waehle_ebene(koordinaten_m: FloatArray) -> Ebene:
    """Projektionsebene: die Achse mit der kleinsten Ausdehnung entfällt.

    Bei Gleichstand (relative Toleranz 1e-9 zur größten Ausdehnung) gilt xy vor xz vor yz
    (U-6). Beispieldatei: x 0,196 m, y 0,484 m, z 0,017 m → ``"xy"``.

    Parameters
    ----------
    koordinaten_m : numpy.ndarray
        Punktkoordinaten ``(P, 3)`` in m.
    """
    if koordinaten_m.ndim != 2 or koordinaten_m.shape[1] != 3 or koordinaten_m.shape[0] < 1:
        raise ValueError(f"koordinaten_m (P, 3) erwartet: {koordinaten_m.shape}")
    ausdehnung = np.ptp(koordinaten_m, axis=0)
    toleranz = _GLEICHSTAND_RTOL * max(float(ausdehnung.max()), 1e-300)
    kleinste = float(ausdehnung.min())
    # Ebene und die dabei entfallende Achse: xy (z), xz (y), yz (x)
    for ebene, entfaellt in (("xy", 2), ("xz", 1), ("yz", 0)):
        if ausdehnung[entfaellt] <= kleinste + toleranz:
            return ebene  # type: ignore[return-value]
    raise AssertionError("unerreichbar: eine Achse hat die kleinste Ausdehnung")  # pragma: no cover


@dataclass(frozen=True, kw_only=True, eq=False)
class SchwingformDaten:
    """Daten von Ansicht 4 (Schwingform bei einer Linie).

    Attributes
    ----------
    f_wahl_hz, f_hz : float
        Gewählte Frequenz und Frequenz der Linie (``f_k*`` der Datei).
    linie : int
        0-basierter Linienindex.
    koordinaten_m : numpy.ndarray
        ``(P, 3)``.
    label : numpy.ndarray
        Punktlabels ``(P,)``.
    ebene : {"xy", "xz", "yz"}
        Voreingestellte Projektionsebene (:func:`waehle_ebene`).
    komponente : str
        ``"X"``, ``"Y"``, ``"Z"`` oder ``"3D"`` (Betrag).
    betrag : numpy.ndarray
        Betrag der Komponente ``(P,)``.
    einheit : str
        Einheit des Betrags.
    quelle : {"cph", "h1", "leistung"}
        Herkunft der Amplitude.
    phase_gueltig : bool
        ``False`` ohne Referenz oder Trigger: nur Betrag.
    referenz : str or None
        Bezugskanal der Phase.
    amplitude : numpy.ndarray or None
        Komplexe Amplitude der Einzelkomponente ``(P,)``; ``None`` ohne Phase oder bei 3D.
    kohaerenz, kohaerenz_ok : numpy.ndarray or None
        γ² und Maske ``γ² ≥ γ²_min`` der Komponente an der Linie ``(P,)``. Ist γ² nicht
        definiert (NaN, ``n_d = 1``: Mittelungsart aus, Zeit, Peak Hold; FG-08 3.2), gilt der
        Punkt als **nicht prüfbar** und nicht als „unsicher“: ``kohaerenz_ok`` ist dort ``True``
        (die Kohärenz widerlegt die Phase nicht), und ``kohaerenz_nicht_pruefbar`` ist ``True``.
    kohaerenz_nicht_pruefbar : numpy.ndarray or None
        ``(P,)`` bool: γ² fehlt (NaN); im lokalen KS: bei mindestens einer der drei
        Ursprungskomponenten. ``None`` wie ``kohaerenz_ok``.
    kohaerenz_min : float or None
        Schwelle γ²_min.
    gueltig : numpy.ndarray
        Gültigkeit je Punkt (M6).
    hinweise : tuple of str
        Hinweise des Kerns.
    lokal : LokalesKs or None
        Lokales KS (R-070), in dem ``betrag`` und ``amplitude`` gelten (X, Y, Z = x', y', z'; die
        Orte bleiben im Geometrie-KS); ``None`` im Ursprungs-KS. Dann ist ``kohaerenz`` NaN
        (nicht transformierbar) und ``kohaerenz_ok`` gilt nur, wenn alle drei Ursprungskomponenten
        kohärent sind.
    annahmen : tuple of AnnahmeEintrag
        Annahmen des lokalen KS (M12, M13) aus ``ks.annahmen``; leer ohne ``ks``.
    """

    f_wahl_hz: float
    f_hz: float
    linie: int
    koordinaten_m: FloatArray
    label: IntArray
    ebene: Ebene
    komponente: str
    betrag: FloatArray
    einheit: str
    quelle: Quelle
    phase_gueltig: bool
    referenz: str | None
    amplitude: ComplexArray | None
    kohaerenz: FloatArray | None
    kohaerenz_ok: BoolArray | None
    kohaerenz_min: float | None
    gueltig: BoolArray
    hinweise: tuple[str, ...]
    lokal: LokalesKs | None = None
    annahmen: tuple[AnnahmeEintrag, ...] = ()
    kohaerenz_nicht_pruefbar: BoolArray | None = None


def standard_bezug(daten: SchwingformDaten) -> int | None:
    """Voreinstellung des Bezugspunkts: größtes ``|v|`` unter Punkten mit ``γ² ≥ γ²_min``.

    Punkte ohne prüfbares γ² (``n_d = 1``) kommen nur in Frage, wenn es keinen prüfbaren Punkt
    gibt (FG-04 3.6).

    Returns
    -------
    int or None
        0-basierter Punktindex; ``None`` ohne Phase oder wenn kein Punkt die Bedingung erfüllt.
    """
    if daten.amplitude is None or daten.kohaerenz_ok is None:
        return None
    betrag = np.abs(daten.amplitude)
    if daten.kohaerenz_nicht_pruefbar is not None:  # prüfbare Punkte zuerst (FG-04 3.6)
        gewaehlt = waehle_bezugspunkt(
            betrag, daten.kohaerenz_ok & ~daten.kohaerenz_nicht_pruefbar, daten.gueltig
        )
        if gewaehlt is not None:
            return gewaehlt
    return waehle_bezugspunkt(betrag, daten.kohaerenz_ok, daten.gueltig)


def schwingform_daten(
    daten: Messdaten,
    cache: PaarCache,
    f_wahl_hz: float,
    *,
    komponente: str = "3D",
    referenz: str | None = None,
    quelle: Quelle = "cph",
    ks: LokalesKs | None = None,
) -> SchwingformDaten:
    """Schwingform bei ``f_wahl_hz`` mit Betrag, Phase und Zuverlässigkeit der Komponente.

    Parameters
    ----------
    daten : Messdaten
        Eingangsdaten.
    cache : PaarCache
        Für γ² der Komponente an der Linie.
    f_wahl_hz : float
        Gewählte Frequenz in Hz (rastet auf die nächste Linie der Datei ein).
    komponente : str
        ``"X"``, ``"Y"``, ``"Z"`` oder ``"3D"``; die Phase gibt es nur für Einzelkomponenten.
    referenz : str, optional
        Referenzkanal; Voreinstellung: erste Referenz der Datei mit Kreuzspektren aller
        Komponenten, sonst ``"Ref1"`` (ohne Phase wird er nicht benutzt).
    quelle : {"cph", "h1"}
        Herkunft der Amplitude (Kern: ``schwingform_aus``).
    ks : LokalesKs, optional
        Lokales KS (R-070): Betrag und Amplitude gelten für x', y', z' (``"X"``, ``"Y"``,
        ``"Z"``), die Orte bleiben im Geometrie-KS. Die Kohärenz einer lokalen Komponente ist
        nicht definiert (``kohaerenz`` NaN); ``kohaerenz_ok`` verlangt alle drei
        Ursprungskomponenten kohärent (wie :func:`.animation_daten.animation_daten`). Ohne ``ks``
        unverändert.

    Raises
    ------
    DarstellungsFehler
        Unbekannte Komponente oder Frequenz außerhalb der Achse (Text des Kerns); mit ``ks``
        außerdem ohne gültige Phase (√AP ist nicht transformierbar).
    """
    if komponente not in KOMPONENTEN:
        raise DarstellungsFehler(f"Unbekannte Komponente {komponente!r}.")
    ref = referenz or _standard_referenz(daten, ("3D",)) or "Ref1"
    try:
        sf = schwingform_aus(
            daten,
            f_wahl_hz,
            referenz=ref,
            quelle="h1" if quelle == "h1" else "cph",
            annahmen=cache.annahmen,
            ks=ks,
        )
    except ValueError as exc:
        raise DarstellungsFehler(str(exc)) from exc
    index = None if komponente == "3D" else ("X", "Y", "Z").index(komponente)
    betrag = sf.betrag_3d_psv if index is None else sf.betrag[:, index]
    amplitude = None
    g2 = ok = nicht_pruefbar = None
    g2_min = None
    if sf.phase_gueltig and sf.amplitude is not None and index is not None:
        amplitude = sf.amplitude[:, index]
        paar_a = cache.paar(KOMPONENTEN_3D[index], ref)
        frf = paar_a.frf
        g2 = frf.kohaerenz[:, sf.linie]
        nicht_pruefbar = g2_ohne_mittelung(paar_a, sf.linie)
        ok = frf.kohaerenz_ok[:, sf.linie] | nicht_pruefbar  # n_d = 1: nicht prüfbar
        g2_min = frf.kohaerenz_min
        if ks is not None:
            # Jede lokale Komponente hängt von allen drei Ursprungskomponenten ab
            if cache.groesse < len(KOMPONENTEN_3D):
                cache.setze_groesse(len(KOMPONENTEN_3D))
            paare = [cache.paar(c, ref) for c in KOMPONENTEN_3D]
            fehlt = np.array([g2_ohne_mittelung(pa, sf.linie) for pa in paare])
            ok = np.all(
                [pa.frf.kohaerenz_ok[:, sf.linie] | fehlt[i] for i, pa in enumerate(paare)],
                axis=0,
            )
            nicht_pruefbar = np.any(fehlt, axis=0)
            g2 = np.full(ok.shape, np.nan, dtype=np.float64)
    return SchwingformDaten(
        f_wahl_hz=sf.f_wahl_hz,
        f_hz=sf.f_hz,
        linie=sf.linie,
        koordinaten_m=daten.punkte.koordinaten_m,
        label=daten.punkte.label,
        ebene=waehle_ebene(daten.punkte.koordinaten_m),
        komponente=komponente,
        betrag=betrag,
        einheit=sf.einheit,
        quelle=sf.quelle,
        phase_gueltig=sf.phase_gueltig,
        referenz=sf.referenz,
        amplitude=amplitude,
        kohaerenz=g2,
        kohaerenz_ok=ok,
        kohaerenz_min=g2_min,
        gueltig=cache.gueltig(),
        hinweise=sf.hinweise,
        lokal=ks,
        annahmen=() if ks is None else ks.annahmen,
        kohaerenz_nicht_pruefbar=nicht_pruefbar,
    )
