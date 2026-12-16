"""Zustand des lokalen Koordinatensystems im Reiter „Auswerten“ (R-070, Design-Brief B2), ohne Qt.

Eine Quelle für Widget (:mod:`.ks_gruppe`) und Reiter: ob das KS an ist, ob die Normale umgekehrt
wird, das berechnete :class:`~ldv_automation.auswertung.lokal_ks.LokalesKs` (oder der Grund, warum
es keines gibt), die Texte der Statuszeile, des Bildstempels und die **Hinweisliste in Priorität**
des Hinweisbands. Das KS gehört zum Punkt der Punktliste (Nutzerentscheidung 2026-12-16); es gibt
genau eine ``AnnahmenStufe2``-Instanz (die des Reiters), der M12-Status steht in ``ks.annahmen``.

Ansichten: Die Gruppe ist in den Ansichten 1, 2 und 4 sichtbar (:func:`ks_sichtbar`); das KS wirkt
dort und in Ansicht 6 (Kennwerttabelle, :func:`ks_wirkt`), nie in 3 und 5. Der Zustand bleibt
beim Ansichtswechsel erhalten und wird nur bei einer anderen Datei zurückgesetzt.

Nicht transformierbare Größen (AP, Kohärenz, H2, Leistungsgröße) zeigen im lokalen KS „–“ mit dem
Tooltip :data:`TEXT_NICHT_DEFINIERT`; es gibt nie einen stillen Rückfall auf das Ursprungs-KS
(ein Fehler des KS sperrt die Darstellung, :attr:`KsZustand.blockiert`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy.typing as npt

from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.auswertung.daten import Messdaten
from ldv_automation.auswertung.lokal_ks import (
    HINWEIS_ERSATZ,
    HINWEIS_M12,
    HINWEIS_UMGEKEHRT,
    HINWEIS_UNSICHER,
    LokalesKs,
    ks_am_punkt,
)

__all__ = [
    "KS_SICHTBAR_ANSICHTEN",
    "KS_WIRKSAME_ANSICHTEN",
    "TEXT_GRUND_ELEMENTE",
    "TEXT_GRUND_PHASE",
    "TEXT_GRUND_PUNKT",
    "TEXT_GRUPPE",
    "TEXT_H1_ERZWUNGEN",
    "TEXT_KS_AN",
    "TEXT_NICHT_DEFINIERT",
    "TEXT_ORTE_URSPRUNG",
    "TEXT_PAUSIERT",
    "TEXT_STANDARDHINWEIS",
    "TEXT_UMKEHREN",
    "TEXT_VERGLEICH_PAUSIERT",
    "KsHinweis",
    "KsZustand",
    "hat_ks_phase",
    "hinweisliste",
    "komponente_text",
    "komponenten_tooltip",
    "ks_label_text",
    "ks_sichtbar",
    "ks_wirkt",
    "m12_offen",
    "sperr_grund",
    "status_text",
    "stempel_zeile",
]

KS_SICHTBAR_ANSICHTEN: tuple[int, ...] = (1, 2, 4)
"""Ansichten, in denen die Gruppe „Lokales KS“ sichtbar ist (UI-1)."""
KS_WIRKSAME_ANSICHTEN: tuple[int, ...] = (1, 2, 4, 6)
"""Ansichten, in denen das KS rechnet (Ansicht 6: lokale Amplituden der Kennwerttabelle)."""

TEXT_GRUPPE = "Lokales KS"
TEXT_KS_AN = "Lokales KS verwenden"
TEXT_UMKEHREN = "Normale umkehren"
TEXT_GRUND_PUNKT = "Punkt wählen (nicht Mittel)"
TEXT_GRUND_ELEMENTE = "Datei enthält keine Flächenelemente"
TEXT_GRUND_PHASE = "KS braucht gültige Phase"
TEXT_PAUSIERT = "KS pausiert (Mittel gewählt)"
"""Sperrgrund bei eingeschaltetem KS und Mittel: der Zustand bleibt gemerkt, wirkt aber nicht."""
TEXT_H1_ERZWUNGEN = "Im lokalen KS wird H1 immer gezeigt (auch bei abgewähltem „H1“)."
TEXT_ORTE_URSPRUNG = "Orte bleiben im Ursprungs-KS"
TEXT_VERGLEICH_PAUSIERT = (
    "Lokales KS wirkt hier nicht, die Spalten „Amplitude lokal“ fehlen: {grund}"
)
TEXT_GRUND_UMKEHREN = "Nur bei eingeschaltetem lokalem KS"
TEXT_NICHT_DEFINIERT = "Im lokalen KS nicht definiert (nicht linear transformierbar)"
"""Tooltip der Größen mit „–“ im lokalen KS (AP, Kohärenz, H2, Leistungsgröße)."""
TEXT_STANDARDHINWEIS = "Lokales KS: M12 Annahme (Sicherheitsgrad plausibel)"
"""Standardhinweis, solange M12 (Komponenten im Geometrie-KS) nicht am Gerät bestätigt ist."""
TEXT_STATUS_AUS = "KS aus"
TEXT_UNSICHER = "Normalenrichtung unsicher; „Normale umkehren“ prüfen."
TEXT_ERSATZ = "x' ersatzweise gewählt (Normale nahe der x-Achse)."
TEXT_FEHLER = "Kein lokales KS am Punkt {label}: {grund}"
_KOMPONENTEN_TOOLTIP = "lokal, z' = Flächennormale am Punkt {label}"
_VORLAUF_UNSICHER = HINWEIS_UNSICHER.split("{", 1)[0]
_VORLAUF_ERSATZ = HINWEIS_ERSATZ.split("{", 1)[0]
_VORLAUF_KEIN_KS = "kein lokales ks"  # Vergleich nach .lower()


def ks_sichtbar(ansicht: int) -> bool:
    """Gruppe „Lokales KS“ sichtbar in der Ansicht ``ansicht`` (1, 2, 4)."""
    return ansicht in KS_SICHTBAR_ANSICHTEN


def ks_wirkt(ansicht: int) -> bool:
    """Das KS rechnet in der Ansicht ``ansicht`` (1, 2, 4 und 6; nie in 3 und 5)."""
    return ansicht in KS_WIRKSAME_ANSICHTEN


def hat_ks_phase(daten: Messdaten) -> bool:
    """Prüft, ob X, Y, Z gegen **eine** Referenz Kreuzspektren mit gültiger Phase haben.

    Das lokale KS dreht die komplexen Komponenten (CPH/H1); ohne Phase oder ohne Kreuzspektren
    aller drei Komponenten zu einer Referenz ist es nicht definiert (FG-06 6).
    """
    if not daten.phase_gueltig:
        return False
    referenzen = {referenz for _antwort, referenz in daten.cp}
    return any(all((f"Vib {c}", r) in daten.cp for c in "XYZ") for r in referenzen)


def sperr_grund(
    *, hat_elemente: bool, phase_ok: bool, punkt: int | None, ks_an: bool = False
) -> str | None:
    """Grund, warum „Lokales KS verwenden“ gesperrt ist (``None`` = bedienbar).

    Reihenfolge: Datei ohne Elemente, ohne gültige Phase, ohne Punkt (Mittel). Ist das KS an
    (gemerkter Zustand) und der Punkt Mittel, lautet der Grund :data:`TEXT_PAUSIERT`.
    """
    if not hat_elemente:
        return TEXT_GRUND_ELEMENTE
    if not phase_ok:
        return TEXT_GRUND_PHASE
    if punkt is None:
        return TEXT_PAUSIERT if ks_an else TEXT_GRUND_PUNKT
    return None


def komponente_text(komponente: str, *, lokal: bool) -> str:
    """Beschriftung einer Komponente: im lokalen KS ``X, Y, Z`` → ``x', y', z'`` (3D bleibt)."""
    if lokal and komponente in ("X", "Y", "Z"):
        return f"{komponente.lower()}'"
    return komponente


def ks_label_text(ks: LokalesKs) -> str:
    """Punkt des KS als Text: Label, sonst „Index n“ (nie leer)."""
    if ks.label is not None:
        return str(ks.label)
    return f"Index {ks.punkt}" if ks.punkt is not None else "?"


def komponenten_tooltip(label: str) -> str:
    """Tooltip der Komponenten im lokalen KS (UI-4)."""
    return _KOMPONENTEN_TOOLTIP.format(label=label)


def m12_offen(ks: LokalesKs) -> bool:
    """M12 (Komponenten im Geometrie-KS) ist nicht bestätigt; Status aus ``ks.annahmen``."""
    return any(e.nr == "M12" and e.ist_annahme for e in ks.annahmen)


def stempel_zeile(ks: LokalesKs) -> str:
    """Stempelzeile des Bildes: „Lokales KS am Punkt {label}[; Normale umgekehrt] · M12 Annahme“."""
    text = f"Lokales KS am Punkt {ks_label_text(ks)}"
    if ks.umgekehrt:
        text += "; Normale umgekehrt"
    if m12_offen(ks):
        text += " · M12 Annahme"
    return text


def status_text(zustand: KsZustand, grund: str | None) -> str:
    """Statuszeile der Gruppe (Text, nie nur Farbe).

    ``grund``: Sperrgrund (:func:`sperr_grund`). Mit KS an: „KS am Punkt {label} · Sicherheitsgrad
    plausibel“ und, solange M12 offen ist, der Standardhinweis als zweite Zeile.
    """
    if grund is not None:
        return grund
    if not zustand.an:
        return TEXT_STATUS_AUS
    if zustand.fehler is not None:
        return f"Kein lokales KS am Punkt {zustand.fehler_label}"
    ks = zustand.ks
    if ks is None:  # noch nicht berechnet
        return TEXT_STATUS_AUS
    text = f"KS am Punkt {ks_label_text(ks)}"
    if ks.umgekehrt:
        text += "; Normale umgekehrt"
    text += " · Sicherheitsgrad plausibel"
    if m12_offen(ks):
        text += f"\n{TEXT_STANDARDHINWEIS}"
    return text


@dataclass(frozen=True)
class KsHinweis:
    """Ein Hinweis des Hinweisbands: Rang 1 bis 5 (Brief B2), Stil ``fehler`` oder ``warn``."""

    rang: int
    stil: str
    text: str


def hinweisliste(zustand: KsZustand, daten_hinweise: Sequence[str] = ()) -> tuple[KsHinweis, ...]:
    """Hinweise in Priorität (Rang 1 zuerst); leer ohne KS.

    1. Fehler „Kein lokales KS am Punkt {label}: {Grund}“ (Stil ``fehler``), dann nichts weiter.
    2. ``orientierung_unsicher``. 3. ``tangentialachse_ersatz``. 4. Hinweise der Daten
    (``FrfDaten.hinweise``, Kohärenz/H2) und sonstige Hinweise des KS (z. B. „nicht normiert“).
    5. Standardhinweis „M12 Annahme“, solange M12 nicht bestätigt ist (aus ``ks.annahmen``).

    Parameters
    ----------
    zustand : KsZustand
        Zustand mit KS oder Fehler.
    daten_hinweise : sequence of str
        Hinweise der gezeichneten Daten; die schon als Rang 2, 3 oder 5 geführten Texte des KS
        (und „Normale umgekehrt“) werden nicht doppelt aufgenommen.
    """
    if not zustand.an:
        return ()
    if zustand.fehler is not None:
        text = zustand.fehler
        if not text.lower().startswith(_VORLAUF_KEIN_KS):
            text = TEXT_FEHLER.format(label=zustand.fehler_label, grund=text)
        else:
            text = text[0].upper() + text[1:]
        return (KsHinweis(1, "fehler", text),)
    ks = zustand.ks
    if ks is None:
        return ()
    liste: list[KsHinweis] = []
    if ks.orientierung_unsicher:
        liste.append(KsHinweis(2, "warn", TEXT_UNSICHER))
    if ks.tangentialachse_ersatz:
        liste.append(KsHinweis(3, "warn", TEXT_ERSATZ))
    bekannt = (HINWEIS_M12, HINWEIS_UMGEKEHRT)
    vorlaeufe = (_VORLAUF_UNSICHER, _VORLAUF_ERSATZ)
    gesehen: set[str] = set()
    for text in (*ks.hinweise, *daten_hinweise):
        if text in bekannt or text.startswith(vorlaeufe) or text in gesehen:
            continue
        gesehen.add(text)
        liste.append(KsHinweis(4, "warn", text))
    if m12_offen(ks):
        liste.append(KsHinweis(5, "warn", TEXT_STANDARDHINWEIS))
    return tuple(sorted(liste, key=lambda h: h.rang))


class KsZustand:
    """Zustand des lokalen KS (Schalter, Ergebnis, Fehler) mit Zwischenspeicher.

    Attributes
    ----------
    an : bool
        „Lokales KS verwenden“.
    umkehren : bool
        „Normale umkehren“ (nur mit ``an`` wirksam).
    ks : LokalesKs or None
        Berechnetes KS; ``None`` ohne ``an``, bei Sperrgrund oder Fehler.
    fehler : str or None
        Text, warum am Punkt kein KS gebildet werden konnte (Normale entartet, Punkt ohne Element).
    fehler_label : str
        Label des Punkts zum Fehler.
    """

    def __init__(self) -> None:
        self.an = False
        self.umkehren = False
        self.ks: LokalesKs | None = None
        self.fehler: str | None = None
        self.fehler_label = ""
        self._schluessel: tuple[object, ...] | None = None

    def zuruecksetzen(self) -> bool:
        """KS aus, Umkehr aus (andere Datei, UI-18); ``True``, wenn sich etwas geändert hat."""
        geaendert = self.an or self.umkehren or self.ks is not None or self.fehler is not None
        self.an = False
        self.umkehren = False
        self.ks = None
        self.fehler = None
        self.fehler_label = ""
        self._schluessel = None
        return geaendert

    @property
    def blockiert(self) -> bool:
        """KS an, aber am Punkt nicht bildbar: die Darstellung zeigt einen Platzhalter."""
        return self.an and self.fehler is not None

    def aktualisiere(
        self,
        *,
        quelle: object,
        koordinaten_m: npt.ArrayLike,
        elemente: Sequence[Sequence[int]],
        punkt: int | None,
        labels: Sequence[int],
        annahmen2: AnnahmenStufe2,
        grund: str | None,
    ) -> None:
        """Bildet das KS am Punkt (nur bei ``an`` ohne Sperrgrund, zwischengespeichert).

        Parameters
        ----------
        quelle : object
            Die geladene Datei (Identität gilt als Teil des Zwischenspeicher-Schlüssels).
        koordinaten_m, elemente : array_like
            Geometrie der Datei (Elemente nach M14).
        punkt : int or None
            0-basierter Punktindex der Punktliste; ``None`` = Mittel.
        labels : sequence of int
            Punktlabels (für Texte).
        annahmen2 : AnnahmenStufe2
            Die **eine** gemeinsame Instanz des Reiters (e_ref, D, M12, M13, Indexbasis).
        grund : str or None
            Sperrgrund aus :func:`sperr_grund`.
        """
        if not self.an or grund is not None or punkt is None:
            self.ks = None
            self.fehler = None
            self._schluessel = None
            return
        schluessel = (quelle, punkt, self.umkehren, annahmen2)
        if self._schluessel is not None and all(
            a is b or a == b for a, b in zip(self._schluessel, schluessel, strict=True)
        ):
            return
        label = int(labels[punkt])
        self.fehler_label = str(label)
        try:
            self.ks = ks_am_punkt(
                koordinaten_m,
                elemente,
                punkt,
                annahmen2=annahmen2,
                umkehren=self.umkehren,
                label=label,
            )
            self.fehler = None
        except ValueError as fehler:
            self.ks = None
            self.fehler = str(fehler)
        self._schluessel = schluessel
