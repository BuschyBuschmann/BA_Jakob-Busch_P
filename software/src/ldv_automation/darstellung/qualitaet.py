"""Darstellung der Qualitäts- und Konsistenzmaße (R-079, FG-09 Abschnitt 6).

Zeichenfunktionen für Kohärenzkarte (:func:`zeichne_kohaerenzkarte`, Aufsicht wie Ansicht 4) und
AutoMAC (:func:`zeichne_auto_mac`) sowie fertige Textzeilen für Bericht, Skript und Oberfläche
(:func:`antriebspunkt_zeilen`, :func:`form_zeilen`). Berechnet wird hier nichts; die Werte kommen
aus :mod:`ldv_automation.auswertung.qualitaet`.

**Nur Ausgabe:** kein Grenzwert, kein Urteil. Beide Bilder nutzen den neutralen Einfarbverlauf mit
fester Skala 0 bis 1. Werte, die auf 1 runden, aber kleiner sind, stehen als „> 0,999“.
"""

from __future__ import annotations

import math
import textwrap
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
from matplotlib import patheffects, rc_context
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.text import Text

from ldv_automation.auswertung.daten import FloatArray
from ldv_automation.auswertung.qualitaet import (
    AntriebspunktMasse,
    AutoMac,
    FormKennwert,
    Kohaerenzkarte,
    Zusammenfassung,
)

from .auswahl import _ACHSE_VON_EBENE, DarstellungsFehler, Ebene, waehle_ebene
from .formate import (
    achsentitel,
    frequenz_text,
    winkel_text,
    zahl_signifikant_text,
    zahl_text,
)
from .schwingform import (
    HINWEIS_DUBLETTEN,
    HINWEIS_LABELS_AUS,
    _abstand_naechster,
    _anzahl_dubletten,
    _erklaerung,
    _farbleiste,
    _platziere,
    _platziere_labels,
    _radien,
    achsengrenzen,
)
from .spitzen import KENNZEICHEN_TEXT
from .stil import Plotstil
from .zeichnung import Zeichnung, layout_rect, platzhalter_anbringen, setze_achsenstil

__all__ = [
    "FUSS_ANTRIEBSPUNKT",
    "FUSS_AUTO_MAC",
    "FUSS_FORMEN",
    "FUSS_KOHAERENZ",
    "KOPF_FORMEN",
    "KartenGroesse",
    "KartenOptionen",
    "antriebspunkt_zeilen",
    "auto_mac_texte",
    "form_zeilen",
    "karten_texte",
    "masszahl_text",
    "prozent_text",
    "zeichne_auto_mac",
    "zeichne_kohaerenzkarte",
]

KartenGroesse = Literal["linie", "band_median", "band_anteil"]
"""γ² an der Linie, Median im Band oder Anteil der Linien mit γ² ≥ γ²_min im Band."""

FUSS_KOHAERENZ = "Niedrige Werte an Knotenlinien sind zu erwarten."
FUSS_ANTRIEBSPUNKT = "notwendige, keine hinreichende Bedingung für einen Antriebspunkt"
FUSS_AUTO_MAC = "keine Eigenformen, ohne Massengewichtung"
FUSS_FORMEN = "C < 1 entsteht auch bei fehlerfreien Daten durch Nachbarmoden."
KOPF_FORMEN: tuple[str, ...] = ("f [Hz]", "C [1]", "δ [°]", "Punkte unter γ²_min", "Kennzeichen")
"""Spaltenköpfe zu :func:`form_zeilen`."""

_G2_3D = "\u03b3²₃D"  # Gamma als Escape (RUF001)
_KENNZEICHEN_PUNKTE = {"zu_wenige_punkte": "zu wenige Punkte", "wenige_punkte": "wenige Punkte"}
_EINS_RESERVE = 1e-12
"""Werte ab 1 - 1e-12 gelten als 1 (Rundung float64, z. B. Diagonale der AutoMAC-Matrix)."""
_MAC_ZAHLEN_MAX = 12
"""Bis zu dieser Zahl von Formen stehen die Werte in den Feldern der Matrix (Lesbarkeit)."""
_MAC_TICKS_MAX = 30


# --- Texte ------------------------------------------------------------------------------------


def masszahl_text(wert: float, stellen: int = 3, *, dezimalkomma: bool = True) -> str:
    """Maß zwischen 0 und 1; „> 0,999“, wenn es auf 1 rundet, aber kleiner ist (NaN „–“)."""
    if wert < 1.0 - _EINS_RESERVE and round(wert, stellen) >= 1.0:
        grenze = zahl_text(1.0 - 10.0**-stellen, stellen, dezimalkomma=dezimalkomma)
        return f"> {grenze}"
    return zahl_text(wert, stellen, dezimalkomma=dezimalkomma)


def prozent_text(anteil: float, stellen: int = 2, *, dezimalkomma: bool = True) -> str:
    """Anteil in Prozent; „> 99,99 %“ bzw. „< 0,01 %“ statt gerundeter 100 bzw. 0 %."""
    prozent = 100.0 * anteil
    schritt = 10.0**-stellen
    if anteil > 0.0 and round(prozent, stellen) <= 0.0:
        return f"< {zahl_text(schritt, stellen, dezimalkomma=dezimalkomma)} %"
    if anteil < 1.0 and round(prozent, stellen) >= 100.0:
        return f"> {zahl_text(100.0 - schritt, stellen, dezimalkomma=dezimalkomma)} %"
    text = zahl_text(prozent, stellen, dezimalkomma=dezimalkomma)
    return text if math.isnan(anteil) else f"{text} %"


def _spanne(werte: Sequence[str]) -> str:
    return werte[0] if werte[0] == werte[-1] else f"{werte[0]} bis {werte[-1]}"


def _zusammenfassung_text(z: Zusammenfassung, grenze: float, komma: bool) -> str:
    g = zahl_text(grenze, None, dezimalkomma=komma)
    punkt = "" if z.label_minimum is None else f" (Punkt {z.label_minimum})"
    return (
        f"Median {masszahl_text(z.median, dezimalkomma=komma)} · "
        f"Minimum {masszahl_text(z.minimum, dezimalkomma=komma)}{punkt} · "
        f"{z.n_unter} von {z.n_gueltig} unter {g} · "
        f"{z.n_nicht_bestimmbar} nicht bestimmbar · {z.n_ungueltig} ungültig"
    )


def karten_texte(
    karte: Kohaerenzkarte, groesse: KartenGroesse = "linie", *, dezimalkomma: bool = True
) -> tuple[str, ...]:
    """Pflichtangaben zur Kohärenzkarte: Größe, Zusammenfassung, Mittelungen, Fußtext.

    Raises
    ------
    DarstellungsFehler
        Bandgröße ohne Band in ``karte``.
    """
    k = dezimalkomma
    kanaele = f"{karte.antwort}/{karte.referenz}"
    name = "Kohärenz γ²"
    if karte.ist_3d:
        kanaele, name = f"Vib X/Y/Z zu {karte.referenz}", f"kohärenter Leistungsanteil {_G2_3D}"
    symbol = _G2_3D if karte.ist_3d else "γ²"
    grenze = zahl_text(karte.kohaerenz_min, None, dezimalkomma=k)
    zeilen: list[str] = []
    if groesse == "linie":
        zeilen.append(f"{name} [1], {kanaele}, {frequenz_text(karte.f_hz, 3, dezimalkomma=k)}")
        zeilen.append(_zusammenfassung_text(karte.zusammenfassung, karte.kohaerenz_min, k))
    else:
        band = karte.band
        if band is None:
            raise DarstellungsFehler("Kohärenzkarte ohne Band: Bandkennwerte nicht verfügbar.")
        f_u = zahl_text(band.f_u_hz, None, dezimalkomma=k)
        f_o = zahl_text(band.f_o_hz, None, dezimalkomma=k)
        bereich = f"im Band {f_u} bis {f_o} Hz ({band.n_linien} Linien)"
        if groesse == "band_median":
            zeilen.append(f"Median {symbol} {bereich}, {kanaele}")
            zeilen.append(_zusammenfassung_text(band.zusammenfassung, karte.kohaerenz_min, k))
        else:
            zeilen.append(f"Anteil Linien mit {symbol} ≥ {grenze} [%] {bereich}, {kanaele}")
        zeilen.extend(band.hinweise)
    n_d = karte.n_d[karte.gueltig & (karte.n_d > 0)]
    if n_d.size:
        lo, hi = int(n_d.min()), int(n_d.max())
        niveau = [zahl_text(1.0 / n, 3, dezimalkomma=k) for n in (hi, lo)]
        zeilen.append(
            f"Mittelungen {_spanne([str(lo), str(hi)])}, Zufallsniveau 1/n_d {_spanne(niveau)}"
        )
    zeilen.extend(karte.hinweise)
    zeilen.append(FUSS_KOHAERENZ)
    return tuple(zeilen)


def antriebspunkt_zeilen(
    masse: AntriebspunktMasse, *, dezimalkomma: bool = True
) -> tuple[tuple[str, str], ...]:
    """Zeilen ``(Bezeichnung, Text)`` zum Antriebspunkt (Prüfdialog, Bericht).

    Ohne Referenz oder ohne das Paar steht nur der Grund. P-08 behält sein Urteil im Prüfdialog;
    hier stehen nur Zahlen.
    """
    k = dezimalkomma
    kopf = ("Antriebspunkt", f"{masse.antwort}/{masse.referenz}")
    if not masse.verfuegbar:
        return (kopf, ("Hinweis", "; ".join(masse.hinweise)))

    def streuung(wert: float) -> str:
        text = zahl_signifikant_text(100.0 * wert, 2, dezimalkomma=k)
        return text if math.isnan(wert) else f"{text} %"

    punkt = "" if masse.label_maximum is None else f" (Punkt {masse.label_maximum})"
    f_u, f_o = (zahl_text(f, None, dezimalkomma=k) for f in masse.band_hz)
    zeilen = [
        kopf,
        (
            "Vorzeichen Re{Y} ≥ 0",
            f"{prozent_text(masse.r, dezimalkomma=k)} von {masse.n_werte} Werten (ganze Achse)",
        ),
        ("einheitliches Vorzeichen", prozent_text(masse.u, dezimalkomma=k)),
        (
            "Streuung der Antriebspunkt-FRF über den Scan",
            f"Median {streuung(masse.d_median)}, Maximum {streuung(masse.d_maximum)}{punkt}; "
            f"aus Zufallsfehler erwartet: Median {streuung(masse.d_zufall_median)}, "
            f"Maximum {streuung(masse.d_zufall_maximum)}",
        ),
        (
            "Grundlage der Streuung",
            f"{masse.n_punkte} Punkte, {masse.n_linien} Linien im Band {f_u} bis {f_o} Hz",
        ),
    ]
    if masse.hinweise:
        zeilen.append(("Hinweis", "; ".join(masse.hinweise)))
    zeilen.append(("Bedeutung", FUSS_ANTRIEBSPUNKT))
    return tuple(zeilen)


def form_zeilen(
    formen: Sequence[FormKennwert], *, dezimalkomma: bool = True
) -> tuple[tuple[str, ...], ...]:
    """Tabellenzeilen der Phasenkollinearität, Spalten :data:`KOPF_FORMEN` (δ in Grad).

    Der Fußtext :data:`FUSS_FORMEN` und das Zufallsniveau 2/(N+1)
    (``kollinearitaet.zufallsniveau``) gehören zur Ausgabe.
    """
    zeilen = []
    for z in formen:
        unter = str(z.n_unter)
        if z.n_nicht_bestimmbar:
            unter += f" ({z.n_nicht_bestimmbar} nicht bestimmbar)"
        texte = [KENNZEICHEN_TEXT.get(x, x) for x in z.spitze.kennzeichen]
        texte += [_KENNZEICHEN_PUNKTE.get(x, x) for x in z.kennzeichen]
        zeilen.append(
            (
                zahl_text(z.spitze.f_k_hz, 3, dezimalkomma=dezimalkomma),
                masszahl_text(z.kollinearitaet.c, dezimalkomma=dezimalkomma),
                winkel_text(z.kollinearitaet.delta_rad, dezimalkomma=dezimalkomma).rstrip("°"),
                unter,
                ", ".join(texte),
            )
        )
    return tuple(zeilen)


def auto_mac_texte(
    am: AutoMac, n_spitzen_gesamt: int | None = None, *, dezimalkomma: bool = True
) -> tuple[str, ...]:
    """Pflichtangaben zum AutoMAC: Auswahl, größtes Nebenelement, Punkte, N, 1/N, Fußtext."""
    k = dezimalkomma
    n = len(am.spitzen)
    auswahl = f"{n} Spitzen" if n != 1 else "1 Spitze"
    if n_spitzen_gesamt is not None and n_spitzen_gesamt > n:
        auswahl = f"Auswahl: {n} von {n_spitzen_gesamt} Spitzen"
    maximum = "–"
    if am.maximum_hz is not None:
        f1, f2 = (zahl_text(f, 3, dezimalkomma=k) for f in am.maximum_hz)
        maximum = f"{masszahl_text(am.maximum, dezimalkomma=k)} ({f1} und {f2} Hz)"
    niveau = zahl_signifikant_text(am.zufallsniveau, 2, dezimalkomma=k)
    zeilen = [
        f"{auswahl} · größtes Nebenelement {maximum}",
        f"{am.n_punkte} Punkte, N = {am.n_freiheitsgrade}"
        f"{' (X, Y, Z)' if am.ist_3d else ' (1D)'}, Quelle {am.quelle.upper()}, "
        f"Zufallsniveau 1/N = {niveau}",
    ]
    zeilen += [_KENNZEICHEN_PUNKTE.get(x, x) for x in am.kennzeichen]
    zeilen += am.hinweise
    zeilen.append(FUSS_AUTO_MAC)
    return tuple(zeilen)


def _fusszeilen(
    fig: Figure,
    stil: Plotstil,
    zeilen: Sequence[str],
    rect: tuple[float, float, float, float],
) -> tuple[Text, tuple[float, float, float, float]]:
    """Setzt die Pflichtangaben unten ins Rechteck und gibt das verbleibende Rechteck zurück."""
    x0, y0, w, h = rect
    breite_pt, hoehe_pt = (72.0 * float(v) for v in fig.get_size_inches())
    rand = 4.0
    zeichen = max(int((w * breite_pt - 2 * rand) / (0.55 * stil.schrift_pt)), 20)
    text = fig.text(
        x0 + rand / breite_pt,
        y0 + rand / hoehe_pt,
        "\n".join(textwrap.fill(z, zeichen) for z in zeilen),
        ha="left",
        va="bottom",
        fontsize=stil.schrift_pt,
        color=stil.achse,
    )
    belegt = float(text.get_window_extent().height) * 72.0 / fig.dpi + 2 * rand
    anteil = belegt / hoehe_pt
    return text, (x0, y0 + anteil, w, max(h - anteil, 0.1))


# --- Kohärenzkarte ----------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class KartenOptionen:
    """Darstellungsoptionen der Kohärenzkarte.

    Attributes
    ----------
    groesse : {"linie", "band_median", "band_anteil"}
        Gezeichnete Größe; Bandgrößen brauchen ``karte.band``.
    ebene : {"xy", "xz", "yz"} or None
        Projektionsebene; ``None`` = kleinste Ausdehnung entfällt.
    punktlabels : bool
        Punktlabels (entfallen bei zu dichten Punkten mit Hinweis).
    """

    groesse: KartenGroesse = "linie"
    ebene: Ebene | None = None
    punktlabels: bool = True

    def __post_init__(self) -> None:
        if self.groesse not in ("linie", "band_median", "band_anteil"):
            raise ValueError(f"unbekannte Größe {self.groesse!r}")
        if self.ebene is not None and self.ebene not in _ACHSE_VON_EBENE:
            raise ValueError(f"unbekannte Ebene {self.ebene!r}")


def _kartenwerte(karte: Kohaerenzkarte, groesse: KartenGroesse) -> tuple[FloatArray, str]:
    if groesse == "linie" or karte.band is None:
        name = f"Leistungsanteil {_G2_3D}" if karte.ist_3d else "Kohärenz γ²"
        return karte.kohaerenz, achsentitel(name, "1")
    name = _G2_3D if karte.ist_3d else "γ²"
    if groesse == "band_median":
        return karte.band.median, achsentitel(f"Median {name}", "1")
    return 100.0 * karte.band.anteil, achsentitel("Anteil Linien", "%")


def zeichne_kohaerenzkarte(
    fig: Figure, karte: Kohaerenzkarte, opt: KartenOptionen, stil: Plotstil
) -> Zeichnung:
    """Zeichnet die Kohärenz je Punkt als Aufsicht (Layout wie Ansicht 4), ohne Titel.

    Füllung: Einfarbverlauf mit fester Skala 0 bis 1 (Anteil: 0 bis 100 %). Punkte unter
    γ²_min tragen ein Kreuz (Zählung, kein Urteil), ungültige Punkte (M6) sind hohle Rauten,
    Punkte ohne bestimmbaren Wert hohle Quadrate. Darunter stehen die Pflichtangaben
    (:func:`karten_texte`).

    Parameters
    ----------
    fig : Figure
        Wird geleert und neu gefüllt; muss ihre endgültige Größe haben.
    karte : Kohaerenzkarte
        Aus :func:`~ldv_automation.auswertung.qualitaet.kohaerenzkarte`.
    opt : KartenOptionen
        Größe, Ebene, Punktlabels.
    stil : Plotstil
        Farben, Verlauf, Schrift.

    Returns
    -------
    Zeichnung
        ``marker`` mit ``"punkte"`` und, falls vorhanden, ``"unter_min"``, ``"ungueltig"``,
        ``"nicht_bestimmbar"``; ``hilfsobjekte`` mit ``"farbleiste"``, ``"angaben"``, ggf.
        ``"zeichenerklaerung"`` und ``"punktlabels"``. Ist die Kohärenz nicht verfügbar, steht der
        Grund als Platzhalter.

    Raises
    ------
    DarstellungsFehler
        Bandgröße ohne Band (vor dem Zeichnen).
    """
    angaben = karten_texte(karte, opt.groesse, dezimalkomma=stil.dezimalkomma)
    werte, titel = _kartenwerte(karte, opt.groesse)
    skala = 100.0 if opt.groesse == "band_anteil" else 1.0  # Anteil in %
    ebene = opt.ebene or waehle_ebene(karte.koordinaten_m)
    i, j = _ACHSE_VON_EBENE[ebene]
    x, y = karte.koordinaten_m[:, i], karte.koordinaten_m[:, j]
    rect = layout_rect(fig)
    with rc_context(stil.rc()):
        fig.clear()
        fig.set_layout_engine("none")
        z = Zeichnung(figure=fig, achsen=())
        if not karte.verfuegbar:
            ax = fig.add_axes((0.1, 0.1, 0.8, 0.8))
            ax.set_axis_off()
            z.achsen = (ax,)
            z.texte.append(platzhalter_anbringen(ax, stil, "; ".join(karte.hinweise)))
            return z
        fuss, rect = _fusszeilen(fig, stil, angaben, rect)
        z.hilfsobjekte["angaben"] = fuss
        z.texte.append(fuss)
        ax = fig.add_axes((0.1, 0.2, 0.5, 0.7))
        rechts = fig.add_axes((0.7, 0.2, 0.25, 0.7))
        rechts.set_axis_off()
        z.achsen = (ax,)
        d_nn = _abstand_naechster(x, y) or 0.01
        xlim, ylim = achsengrenzen(x, y, d_nn)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(achsentitel(ebene[0], "m"))
        ax.set_ylabel(achsentitel(ebene[1], "m"))
        setze_achsenstil(ax, stil)
        _platziere(fig, ax, rechts, rect, (xlim[1] - xlim[0]) / (ylim[1] - ylim[0]))
        k = 72.0 / fig.dpi
        d_pt = d_nn * float(ax.get_window_extent().width) * k / (xlim[1] - xlim[0])
        ungueltig = ~karte.gueltig
        endlich = np.isfinite(werte)
        fehlt = karte.gueltig & ~endlich
        normal = karte.gueltig & endlich
        radius, r_max = _radien(np.ones_like(werte), normal, d_pt, einheitlich=True)
        flaeche = (2 * r_max) ** 2
        z.marker["punkte"] = ax.scatter(
            x[normal], y[normal], c=werte[normal], cmap=stil.verlauf(), norm=Normalize(0.0, skala),
            s=flaeche, edgecolors=stil.achse, linewidths=0.6, zorder=3,
        )  # fmt: skip
        eintraege: list[tuple[Line2D, str]] = []
        unter = np.zeros(werte.shape, dtype=np.bool_)
        if opt.groesse != "band_anteil":  # der Anteil ist kein γ²
            unter = normal & (np.where(endlich, werte, 1.0) < karte.kohaerenz_min)
        if np.any(unter):
            (kreuz,) = ax.plot(
                x[unter], y[unter], linestyle="none", marker="x", markersize=1.4 * r_max,
                color=stil.achse, zorder=5,
            )  # fmt: skip
            # heller Rand: das Kreuz bleibt auch auf dunkler Füllung (γ² knapp unter der Grenze)
            kreuz.set_path_effects([patheffects.withStroke(linewidth=3.0, foreground=stil.flaeche)])
            z.marker["unter_min"] = kreuz
            grenze = zahl_text(karte.kohaerenz_min, None, dezimalkomma=stil.dezimalkomma)
            eintraege.append(
                (
                    Line2D([], [], linestyle="none", marker="x", color=stil.achse, markersize=6),
                    f"unter {grenze} ({int(np.count_nonzero(unter))})",
                )
            )
        for maske, form, schluessel, text in (
            (ungueltig, "D", "ungueltig", "ungültig (M6)"),
            (fehlt, "s", "nicht_bestimmbar", "nicht bestimmbar"),
        ):
            if not np.any(maske):
                continue
            z.marker[schluessel] = ax.scatter(
                x[maske], y[maske], marker=form, s=flaeche / 2.0, facecolors=stil.flaeche,
                edgecolors=stil.text_gedaempft, linewidths=1.0, zorder=3,
            )  # fmt: skip
            eintraege.append(
                (
                    Line2D([], [], linestyle="none", marker=form, markersize=6,
                           markerfacecolor=stil.flaeche, markeredgecolor=stil.text_gedaempft),
                    f"{text} ({int(np.count_nonzero(maske))})",
                )
            )  # fmt: skip
        if opt.punktlabels:
            keine = np.zeros(werte.shape, dtype=np.bool_)
            labels = _platziere_labels(
                ax, x, y, karte.label, radius, np.zeros(werte.shape), keine, None, 0.0, d_pt,
                r_max, stil,
            )  # fmt: skip
            if labels is None:
                z.hinweise = (*z.hinweise, HINWEIS_LABELS_AUS)
            else:
                z.hilfsobjekte["punktlabels"] = labels
        dubletten = _anzahl_dubletten(x, y)
        if dubletten:
            z.hinweise = (*z.hinweise, HINWEIS_DUBLETTEN.format(n=dubletten))
        spalte_pt = float(rechts.get_window_extent().width) * k
        y_unten = 1.0
        legende = _erklaerung(rechts, stil, eintraege, 1.0, spalte_pt)
        if legende is not None:
            z.hilfsobjekte["zeichenerklaerung"] = legende
            ext = legende.get_window_extent()
            y_unten = (float(ext.y0) - float(rechts.bbox.y0)) / float(rechts.bbox.height)
        hoehe = max(min(y_unten - 0.08, 0.8), 0.15)
        cax = rechts.inset_axes((0.1, 0.04, 0.15, hoehe))
        z.hilfsobjekte["farbleiste"] = _farbleiste(
            fig, cax, z.marker["punkte"], titel, stil, ticks=[skala * t / 5 for t in range(6)]
        )
    return z


# --- AutoMAC ----------------------------------------------------------------------------------


def zeichne_auto_mac(
    fig: Figure, am: AutoMac, stil: Plotstil, *, n_spitzen_gesamt: int | None = None
) -> Zeichnung:
    """Zeichnet die AutoMAC-Matrix mit fester Skala 0 bis 1 und Frequenzen an den Achsen.

    Bis zu 12 Formen stehen die Werte in den Feldern; nicht bestimmbare Felder sind leer mit „–“.
    Darunter stehen die Pflichtangaben (:func:`auto_mac_texte`).

    Parameters
    ----------
    fig : Figure
        Wird geleert und neu gefüllt; muss ihre endgültige Größe haben.
    am : AutoMac
        Aus :func:`~ldv_automation.auswertung.qualitaet.auto_mac_spitzen`.
    stil : Plotstil
        Farben, Verlauf, Schrift.
    n_spitzen_gesamt : int, optional
        Zahl aller Spitzen, damit die Auswahl genannt wird.

    Returns
    -------
    Zeichnung
        ``hilfsobjekte`` mit ``"matrix"`` (Bild), ``"farbleiste"``, ``"angaben"`` und
        ``"zellen"`` (Zahlen in den Feldern). Ohne Spitze ein Platzhalter.
    """
    s = len(am.spitzen)
    rect = layout_rect(fig)
    with rc_context(stil.rc()):
        fig.clear()
        z = Zeichnung(figure=fig, achsen=())
        if s == 0:
            fig.set_layout_engine("none")
            ax = fig.add_axes((0.1, 0.1, 0.8, 0.8))
            ax.set_axis_off()
            z.achsen = (ax,)
            z.texte.append(platzhalter_anbringen(ax, stil, "; ".join(am.hinweise)))
            return z
        fig.set_layout_engine("none")
        angaben = auto_mac_texte(am, n_spitzen_gesamt, dezimalkomma=stil.dezimalkomma)
        fuss, rest = _fusszeilen(fig, stil, angaben, rect)
        z.hilfsobjekte["angaben"] = fuss
        z.texte.append(fuss)
        fig.set_layout_engine("constrained", rect=rest)
        ax = fig.add_subplot()
        z.achsen = (ax,)
        verlauf = stil.verlauf().with_extremes(bad=stil.flaeche)
        bild = ax.imshow(
            np.ma.masked_invalid(am.matrix), cmap=verlauf, norm=Normalize(0.0, 1.0),
            interpolation="nearest", origin="upper", aspect="equal",
        )  # fmt: skip
        z.hilfsobjekte["matrix"] = bild
        schritt = max(1, math.ceil(s / _MAC_TICKS_MAX))
        ticks = np.arange(0, s, schritt)
        texte = [
            zahl_text(float(am.frequenz_hz[t]), 3, dezimalkomma=stil.dezimalkomma) for t in ticks
        ]
        ax.set_xticks(ticks, texte, rotation=90)
        ax.set_yticks(ticks, texte)
        ax.tick_params(colors=stil.achse, labelsize=stil.schrift_pt * (1.0 if s <= 12 else 0.75))
        ax.set_xlabel(achsentitel("Frequenz", "Hz"))
        ax.set_ylabel(achsentitel("Frequenz", "Hz"))
        for spine in ax.spines.values():
            spine.set_color(stil.achse)
        zellen: list[Text] = []
        for zeile in range(s):
            for spalte in range(s):
                wert = float(am.matrix[zeile, spalte])
                if s > _MAC_ZAHLEN_MAX and not math.isnan(wert):
                    continue
                zellen.append(
                    ax.text(
                        spalte,
                        zeile,
                        masszahl_text(wert, 2, dezimalkomma=stil.dezimalkomma),
                        ha="center",
                        va="center",
                        fontsize=stil.schrift_pt * 0.75,
                        color=stil.flaeche if wert > 0.5 else stil.achse,
                    )
                )
        z.hilfsobjekte["zellen"] = zellen
        cb = fig.colorbar(ScalarMappable(norm=Normalize(0.0, 1.0), cmap=verlauf), ax=ax)
        cb.set_label(achsentitel("AutoMAC der Betriebsschwingformen", "1"), color=stil.achse)
        cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        cb.ax.set_yticklabels(
            [zahl_text(t / 5, 1, dezimalkomma=stil.dezimalkomma) for t in range(6)]
        )
        cb.ax.tick_params(labelsize=stil.schrift_pt, colors=stil.achse)
        cb.outline.set_edgecolor(stil.achse)
        z.hilfsobjekte["farbleiste"] = cb
        # Layout festhalten: Ein bleibendes ``rect`` würde beim erneuten Zeichnen in dieselbe
        # Figure jedes Mal weiter verkleinert (layout_rect).
        fig.draw_without_rendering()
        fig.set_layout_engine("none")
    return z
