"""Abschnitte des Berichts: Die Zellen rufen diese Funktionen auf (R-074).

Es wird nichts Neues berechnet: Werte kommen aus :func:`ldv_automation.auswertung.werte_aus`,
Bilder aus :mod:`ldv_automation.darstellung`. ζ steht nur mit Bandgrenzen und Methode (R-055).
Fehlt etwas (Referenz, Komponente, Spitzen), steht an der Stelle ein Hinweis, kein Abbruch.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

import numpy as np

from ldv_automation.auswertung import Auswertung, Messdaten, laden
from ldv_automation.auswertung.baender import Bandwert
from ldv_automation.auswertung.export import METHODE_SPITZEN, sha256_datei
from ldv_automation.auswertung.laden import Geladen, LadeFehler
from ldv_automation.auswertung.plausibilitaet import Antriebsart, Pruefergebnis
from ldv_automation.auswertung.qualitaet import (
    ANTRIEBSPUNKT,
    UEBERSCHRIFT,
    Qualitaet,
    werte_qualitaet_aus,
)
from ldv_automation.auswertung.spitzen import Spitze
from ldv_automation.darstellung.auswahl import (
    KOMPONENTEN,
    DarstellungsFehler,
    PaarCache,
    frf_daten,
    gesamtband,
    schwingform_daten,
    spektrum_daten,
    spitzen_daten_frf,
    standard_bezug,
    verfuegbare_groessen,
)
from ldv_automation.darstellung.formate import (
    frequenz_text,
    zahl_kurz_text,
    zahl_signifikant_text,
    zahl_text,
)
from ldv_automation.darstellung.frf import FrfOptionen, zeichne_frf
from ldv_automation.darstellung.qualitaet import (
    FUSS_FORMEN,
    KOPF_FORMEN,
    KartenOptionen,
    antriebspunkt_zeilen,
    form_zeilen,
    karten_texte,
    zeichne_auto_mac,
    zeichne_kohaerenzkarte,
)
from ldv_automation.darstellung.schwingform import SchwingformOptionen, zeichne_schwingform
from ldv_automation.darstellung.spektrum import SpektrumOptionen, zeichne_spektrum
from ldv_automation.darstellung.spitzen import (
    KENNZEICHEN_TEXT,
    SpitzenOptionen,
    zeichne_spitzen,
)
from ldv_automation.protokoll.version import BuildInfo, ermittle_build_info

from .anzeige import Bild, Text, dezimalkomma, maskiere, tabelle, zeichne_bild

__all__ = [
    "Abschnitt",
    "annahmen",
    "antriebspunkt",
    "antriebspunkt_aus",
    "auto_mac",
    "formen_uebersicht",
    "formentabelle",
    "frf",
    "gesamtband",
    "herkunft",
    "kennwerte",
    "kohaerenz",
    "lade_messung",
    "pruefungen",
    "qualitaetsmasse",
    "schwingform",
    "software_text",
    "spektrum",
    "spitzen_auswahl",
    "spitzenkurve",
    "standard_paar",
]

Paar = tuple[str, str]

OHNE_WERT = "–"
WARNZEICHEN = "⚠"
KEINE_REFERENZ = (
    "Nicht verfügbar: Die Datei enthält keinen Referenzkanal mit Kreuzspektrum. H1, H2, "
    "Kohärenz, Spitzen und Schwingformen brauchen eine Referenz."
)
KEINE_SPITZE = "Keine Spitze gefunden."

PRUEF_RANG = ("fehler", "warnung", "hinweis", "nicht_pruefbar", "ok")
"""Reihenfolge der Prüftabelle: Auffälliges zuerst."""
PRUEF_WORTE = {
    "ok": "ok",
    "warnung": "Warnung",
    "fehler": "Fehler",
    "hinweis": "Hinweis",
    "nicht_pruefbar": "nicht prüfbar",
}
_PRUEF_MEHRZAHL = {**PRUEF_WORTE, "warnung": "Warnungen", "hinweis": "Hinweise"}

_HASH_ZEICHEN = 12


@dataclass(frozen=True)
class Abschnitt:
    """Text und Bild eines Abschnitts; ohne Bild steht dort ein kurzer Text."""

    text: Text
    bild: Bild | Text


def _ohne_bild(text: str) -> Abschnitt:
    return Abschnitt(Text(text), Text("*(kein Bild)*"))


# --- Laden und Auswahl -----------------------------------------------------------------------


def lade_messung(pfad: str, sha256_erwartet: str, ordner: Path = Path()) -> Geladen:
    """Lädt die Messdatei des Berichts und prüft, dass es dieselbe Datei ist.

    Parameters
    ----------
    pfad : str
        Gespeicherter Ort der Messdatei.
    sha256_erwartet : str
        Prüfsumme der Datei beim Erzeugen des Berichts.
    ordner : Path, optional
        Dort wird eine Datei gleichen Namens gesucht, wenn der gespeicherte Ort nicht passt.
        Voreinstellung ist der Arbeitsordner; bei Jupyter ist das der Ordner des Notebooks.

    Raises
    ------
    LadeFehler
        Datei nicht gefunden, verändert oder nicht lesbar.
    """
    namen = dict.fromkeys((Path(pfad).name, PureWindowsPath(pfad).name))
    kandidaten = [Path(pfad), *(ordner / name for name in namen)]
    vorhanden = [k for k in kandidaten if k.is_file()]
    if not vorhanden:
        raise LadeFehler(f"Messdatei nicht gefunden: {pfad}, auch nicht im Ordner {ordner}.")
    for datei in vorhanden:
        if sha256_datei(datei) == sha256_erwartet:
            geladen = laden.lade_svd(datei)
            herkunft_ = geladen.messdaten.herkunft
            if herkunft_ is None or herkunft_.sha256 != sha256_erwartet:
                raise LadeFehler(f"Messdatei beim Lesen verändert: {datei}")
            return geladen
    raise LadeFehler(
        f"Messdatei verändert: {vorhanden[0]} hat eine andere Prüfsumme (SHA-256) als beim "
        "Erzeugen des Berichts."
    )


def standard_paar(daten: Messdaten) -> Paar | None:
    """Kanalpaar des Berichts: Vib Z vor Vib Y vor Vib X mit der ersten Referenz der Datei."""
    for kanal in ("Vib Z", "Vib Y", "Vib X"):
        for paar in daten.cp:
            if paar[0] == kanal:
                return paar
    return next(iter(daten.cp), None)


def antriebspunkt_aus(kanalpaare: Iterable[Paar]) -> tuple[str, str, Antriebsart] | None:
    """Treibpunkt für P-08, wenn die Datei das Kreuzspektrum dazu enthält, sonst ``None``."""
    return ANTRIEBSPUNKT if ANTRIEBSPUNKT[:2] in set(kanalpaare) else None


def spitzen_auswahl(auswertung: Auswertung, paar: Paar | None, anzahl: int) -> tuple[Spitze, ...]:
    """Die ``anzahl`` höchsten Spitzen des Betragsmittels |H1|, nach Frequenz sortiert."""
    if paar is None:
        return ()
    alle = auswertung.paare[paar].spitzen.spitzen
    hoechste = sorted(alle, key=lambda s: s.hoehe, reverse=True)[:anzahl]
    return tuple(sorted(hoechste, key=lambda s: s.f_sp_hz))


# --- Texte und Tabellen ----------------------------------------------------------------------


def software_text(info: BuildInfo | None = None) -> str:
    """Version und Git-Hash der laufenden Software, z. B. „0.5.0 · Git-Hash 1a2b3c4d5e6f“."""
    info = info or ermittle_build_info()
    hash_text = info.git_hash[:_HASH_ZEICHEN] if info.git_hash else "unbekannt"
    zusatz = " (Arbeitsbaum geändert)" if info.git_dirty else ""
    return f"{info.paket_version} · Git-Hash {hash_text}{zusatz}"


def herkunft(geladen: Geladen, erzeugt_mit: str) -> Text:
    """Datei, Prüfsumme, Softwareversion und Einstellungen der Messung."""
    h = geladen.messdaten.herkunft
    e = geladen.einstellungen
    if e.mittelung is None:
        mittelung = "nicht lesbar"
    elif e.mittelung.typ == 0:
        mittelung = "aus"
    else:
        mittelung = f"{e.mittelung.anzahl} ({e.mittelung.typ_name})"
    jetzt = software_text()
    zeilen: list[tuple[str, object]] = [
        ("Messdatei", h.pfad if h else OHNE_WERT),
        ("SHA-256", h.sha256 if h else OHNE_WERT),
        ("Dateizeit", (h and h.dateizeit) or OHNE_WERT),
        ("PSV-Version", (h and h.programmversion) or OHNE_WERT),
        ("Bericht erzeugt mit", erzeugt_mit),
        ("Ausgeführt mit", jetzt),
        ("Bandbreite", f"{zahl_text(e.bandbreite_hz)} Hz"),
        ("Linien", e.linien),
        ("Frequenzauflösung Δf", f"{zahl_text(e.delta_f_hz)} Hz"),
        ("Mittelung", mittelung),
        ("Messpunkte", e.punkte),
        ("Referenzkanäle", ", ".join(f"{n} [{u}]" for n, u in e.referenzen) or "keine"),
    ]
    text = tabelle(("Angabe", "Wert"), zeilen)
    if jetzt != erzeugt_mit:
        text += (
            f"\n\n**{WARNZEICHEN} Ausgeführt mit einer anderen Softwareversion** als beim "
            "Erzeugen des Berichts. Werte können abweichen (andere Softwareversion)."
        )
    return Text(text)


def annahmen(auswertung: Auswertung) -> Text:
    """Annahmen M1 bis M11 mit Wert und Status; unbestätigte sind gekennzeichnet."""
    liste = auswertung.annahmen_liste
    offen = sum(a.ist_annahme for a in liste)
    zeilen = [
        (
            a.nr,
            a.beschreibung,
            dezimalkomma(a.wert),
            f"{WARNZEICHEN} {a.status}" if a.ist_annahme else a.status,
        )
        for a in liste
    ]
    return Text(
        f"{offen} von {len(liste)} Werten sind unbestätigte Annahmen ({WARNZEICHEN}).\n\n"
        + tabelle(("Nr", "Bedeutung", "Wert", "Status"), zeilen)
    )


def _hz(f_hz: float) -> str:
    """Frequenz mit drei Nachkommastellen ohne Einheit (die Einheit steht im Tabellenkopf)."""
    return frequenz_text(f_hz, 3).removesuffix(" Hz") if math.isfinite(f_hz) else OHNE_WERT


def _zeta_vollstaendig(s: Spitze) -> bool:
    return all(math.isfinite(w) for w in (s.zeta, s.f_l_hz, s.f_r_hz))


def spitzen_zeile(nr: int, s: Spitze) -> tuple[str, ...]:
    """Tabellenzeile einer Spitze; ζ nur zusammen mit Bandgrenzen und Methode (R-055)."""
    if _zeta_vollstaendig(s):
        daempfung = (
            zahl_signifikant_text(s.zeta, 2),
            _hz(s.f_l_hz),
            _hz(s.f_r_hz),
            METHODE_SPITZEN,
        )
    else:
        daempfung = (OHNE_WERT,) * 4
    worte = ", ".join(KENNZEICHEN_TEXT.get(k, k) for k in s.kennzeichen)
    return (
        str(nr),
        _hz(s.f_sp_hz),
        zahl_kurz_text(s.hoehe),
        *daempfung,
        f"{WARNZEICHEN} {worte}" if worte else "",
    )


def _liste(texte: Iterable[str]) -> list[str]:
    return [f"- {maskiere(t)}" for t in texte]


def _band_zeile(b: Bandwert) -> tuple[str, ...]:
    """Zeile der Bändertabelle (Mittelwerte; Texte wie in der Oberfläche)."""
    if b.art == "ap":
        bezug = f"Leistungsmittel {b.kanal} (Punktmittel)"
    else:
        bezug = f"kohärentes Spektrum {b.kanal} (Betragsmittel)"
    if (b.obergrenze or b.peak_hold) and b.status:
        bezug = f"{bezug}, {b.status}"
    wert = float(np.asarray(b.rms))
    text = OHNE_WERT  # kein Effektivwert definiert (z. B. Peak Hold, Exponentialfenster)
    if math.isfinite(wert):
        text = f"{'≤ ' if b.obergrenze else ''}{zahl_signifikant_text(wert, 4)} {b.einheit}"
    return (_hz(b.f_u_hz), _hz(b.f_o_hz), text, bezug)


def kennwerte(auswertung: Auswertung, paar: Paar | None) -> Text:
    """Alle Spitzen des Paars mit Dämpfung und die Effektivwerte der Bänder."""
    teile: list[str] = []
    if paar is None:
        teile.append(KEINE_REFERENZ)
    else:
        p = auswertung.paare[paar]
        spitzen = p.spitzen.spitzen
        name = maskiere("/".join(paar))
        teile.append(f"**Spitzen des Betragsmittels |H1|, {name}**")
        if spitzen:
            kopf = ("Nr", "f_sp [Hz]", f"Höhe [{p.frf.einheit}]", "ζ", "band_u_hz [Hz]",
                    "band_o_hz [Hz]", "Methode", "Kennzeichen")  # fmt: skip
            teile.append(tabelle(kopf, (spitzen_zeile(i, s) for i, s in enumerate(spitzen, 1))))
            teile.append(
                "ζ gilt für das Betragsmittel |H1| und ist kein Modaldämpfungswert eines "
                "einzelnen Punktes."
            )
            fehler = ", ".join(
                str(i)
                for i, s in enumerate(spitzen, 1)
                if math.isfinite(s.zeta) and not _zeta_vollstaendig(s)
            )
            if fehler:
                teile.append(f"{WARNZEICHEN} ζ ohne Bandgrenzen, nicht gezeigt: Nr. {fehler}")
        else:
            teile.append(KEINE_SPITZE)
        teile += [f"{WARNZEICHEN} {maskiere(h)}" for h in p.spitzen.hinweise]
        teile.append("\n".join(["Grenzen der Spitzensuche:", "", *_liste(p.spitzen.grenzen)]))
    kanal = None if paar is None else "/".join(paar)
    baender = [
        b
        for b in auswertung.baender
        if b.mittel
        and b.rms is not None
        and (
            (b.art == "ap" and b.kanal.startswith("Vib "))
            or (b.art == "spektrum_kohaerent" and b.kanal == kanal)
        )
    ]
    if baender:
        teile.append("**Effektivwerte je Band**")
        kopf_band = ("f_u [Hz]", "f_o [Hz]", "Effektivwert", "Bezug")
        teile.append(tabelle(kopf_band, (_band_zeile(b) for b in baender)))
    return Text("\n\n".join(teile))


def pruefungen(auswertung: Auswertung) -> Text:
    """Plausibilitätsprüfungen P-01 bis P-13 (Auffälliges zuerst) und Hinweise."""
    ergebnisse = auswertung.pruefungen

    def rang(p: Pruefergebnis) -> tuple[int, str]:
        return PRUEF_RANG.index(p.status), p.id

    anzahl = {s: sum(p.status == s for p in ergebnisse) for s in PRUEF_RANG}
    worte = ", ".join(
        f"{n} {(PRUEF_WORTE if n == 1 else _PRUEF_MEHRZAHL)[s]}" for s, n in anzahl.items() if n
    )
    zeilen = []
    for p in sorted(ergebnisse, key=rang):
        zeichen = f"{WARNZEICHEN} " if p.status in ("warnung", "fehler") else ""
        zeilen.append(
            (p.id, zeichen + PRUEF_WORTE[p.status], p.titel, p.bezug, dezimalkomma(p.grund))
        )
    kopf = ("Nr", "Ergebnis", "Prüfung", "Bezug", "Text")
    return Text(f"Prüfung: {worte}\n\n{tabelle(kopf, zeilen)}")


# --- Bilder ----------------------------------------------------------------------------------


def _saetze(bild: Bild) -> str:
    return "".join(f"\n\n{maskiere(h)}" for h in bild.hinweise)


def _punkte_text(cache: PaarCache) -> str:
    gueltig = cache.gueltig()
    return f"{int(np.count_nonzero(gueltig))} von {gueltig.size} Punkten"


def spektrum(auswertung: Auswertung, cache: PaarCache) -> Abschnitt:
    """Spektren der Komponenten X, Y, Z, gemittelt über die gültigen Punkte."""
    daten = auswertung.daten
    komponenten = [c for c in KOMPONENTEN if f"Vib {c}" in daten.ap]
    if not komponenten:
        return _ohne_bild("Nicht verfügbar: Die Datei enthält keinen Vibrometerkanal.")
    mit_referenz = verfuegbare_groessen(daten, komponenten)["kohaerent"] is None
    kurven = spektrum_daten(
        daten,
        cache,
        punkt=None,
        komponenten=komponenten,
        groesse="kohaerent" if mit_referenz else "leistung",
    )
    bild = zeichne_bild(zeichne_spektrum, kurven, SpektrumOptionen(), "Spektrum")
    text = (
        "Kohärentes Spektrum |CPH| mit Phasenbezug zur Referenz."
        if mit_referenz
        else "Leistungsspektrum √AP mit Rauschen, ohne Phase (keine Referenz zu allen Komponenten)."
    )
    return Abschnitt(Text(maskiere(text) + _saetze(bild)), bild)


def frf(cache: PaarCache, paar: Paar | None) -> Abschnitt:
    """H1, H2 (Betragsmittel) und Kohärenz des Paars."""
    if paar is None:
        return _ohne_bild(KEINE_REFERENZ)
    bild = zeichne_bild(zeichne_frf, frf_daten(cache, *paar, punkt=None), FrfOptionen(), "FRF")
    text = (
        f"{'/'.join(paar)}: Betragsmittel |H1| und |H2| und Mittel der Kohärenz γ² über "
        f"{_punkte_text(cache)}. Das Mittel der Beträge hat keine Phase."
    )
    return Abschnitt(Text(maskiere(text) + _saetze(bild)), bild)


def spitzenkurve(cache: PaarCache, paar: Paar | None) -> Abschnitt:
    """Betragsmittel |H1| mit den gefundenen Spitzen."""
    if paar is None:
        return _ohne_bild(KEINE_REFERENZ)
    daten = spitzen_daten_frf(cache, *paar)
    bild = zeichne_bild(zeichne_spitzen, daten, SpitzenOptionen(), "Spitzen")
    text = f"Spitzen des Betragsmittels |H1|, {'/'.join(paar)}, über {_punkte_text(cache)}."
    return Abschnitt(Text(maskiere(text) + _saetze(bild)), bild)


def formen_uebersicht(auswertung: Auswertung, paar: Paar | None, formen: Sequence[Spitze]) -> Text:
    """Welche Spitzen als Schwingform gezeigt werden."""
    if paar is None:
        return Text(KEINE_REFERENZ)
    alle = auswertung.paare[paar].spitzen.spitzen
    if not alle:
        return Text(f"{KEINE_SPITZE} Deshalb gibt es keine Schwingform.")
    text = (
        f"Gezeigt werden Schwingformen an {len(formen)} von {len(alle)} Spitzen, nach Höhe "
        f"gewählt und nach Frequenz sortiert ({maskiere('/'.join(paar))}). Es sind "
        "Betriebsschwingformen, keine Eigenformen."
    )
    if formen:
        zeilen = [(i, alle.index(s) + 1, _hz(s.f_sp_hz)) for i, s in enumerate(formen, start=1)]
        text += "\n\n" + tabelle(("Schwingform", "Spitze Nr", "f_sp [Hz]"), zeilen)
    return Text(text)


def schwingform(
    auswertung: Auswertung, cache: PaarCache, paar: Paar | None, formen: Sequence[Spitze], nr: int
) -> Abschnitt:
    """Schwingform an der Spitze ``nr`` (1-basiert) der Auswahl.

    Gezeigt wird die Komponente des Paars mit der Phase relativ zu einem Bezugspunkt. Diese ist
    unabhängig von der Polarität der Referenz (M8). Ohne Bezugspunkt steht nur der Betrag.
    """
    if paar is None:
        return _ohne_bild(KEINE_REFERENZ)
    if not 1 <= nr <= len(formen):
        return _ohne_bild(f"Keine Spitze Nr. {nr} in der Auswahl ({len(formen)} Spitzen).")
    spitze = formen[nr - 1]
    antwort, referenz = paar
    if not antwort.startswith("Vib "):
        return _ohne_bild(f"Kein Vibrometerkanal, keine Schwingform ({maskiere(antwort)}).")
    try:
        daten = schwingform_daten(
            auswertung.daten,
            cache,
            spitze.f_k_hz,
            komponente=antwort.removeprefix("Vib "),
            referenz=referenz,
        )
    except DarstellungsFehler as exc:
        return _ohne_bild(f"Nicht verfügbar: {maskiere(exc)}")
    bezug = standard_bezug(daten)
    optionen = SchwingformOptionen(
        darstellung="betrag" if bezug is None else "phase_relativ",
        bezug=bezug,
        spitzen_kennzeichen=spitze.kennzeichen,
    )
    bild = zeichne_bild(zeichne_schwingform, daten, optionen, f"Schwingform {nr}")
    if bezug is None:
        phase = "Gezeigt ist nur der Betrag: Kein Punkt eignet sich als Bezugspunkt der Phase."
    else:
        phase = (
            f"Phase relativ zum Bezugspunkt {int(daten.label[bezug])}, unabhängig von der "
            "Polarität der Referenz (M8)."
        )
    text = (
        f"**Schwingform {nr}: {maskiere(antwort)} bei {frequenz_text(spitze.f_sp_hz, 3)}** "
        f"(gezeigte Linie: {frequenz_text(daten.f_hz, 3)}). {phase}"
    )
    return Abschnitt(Text(text + _saetze(bild)), bild)


# --- Qualitätsmaße (R-079) -------------------------------------------------------------------


def qualitaetsmasse(
    auswertung: Auswertung, paar: Paar | None, formen: Sequence[Spitze]
) -> Qualitaet | None:
    """Qualitätsmaße für die gezeigten Schwingformen (FG-09); ``None`` ohne Referenz."""
    if paar is None:
        return None
    return werte_qualitaet_aus(auswertung, paar, spitzen=formen)


def antriebspunkt(masse: Qualitaet | None) -> Text:
    """Überschrift der Qualitätsmaße und Kennzahlen des Antriebspunkts (Zahlen, kein Urteil)."""
    if masse is None:
        return Text(KEINE_REFERENZ)
    zeilen = tabelle(("Antriebspunkt", "Wert"), antriebspunkt_zeilen(masse.antriebspunkt))
    return Text(f"**{UEBERSCHRIFT}**\n\n{zeilen}")


def kohaerenz(masse: Qualitaet | None) -> Abschnitt:
    """Kohärenzkarte des Paars an der höchsten gezeigten Spitze; 3D-Kennzahlen als Text."""
    if masse is None:
        return _ohne_bild(KEINE_REFERENZ)
    if masse.kohaerenz is None:
        return _ohne_bild("; ".join(maskiere(h) for h in masse.hinweise))
    bild = zeichne_bild(zeichne_kohaerenzkarte, masse.kohaerenz, KartenOptionen(), "Kohärenzkarte")
    text = "Kohärenzkarte an der höchsten der gezeigten Spitzen."
    if masse.kohaerenz_3d is not None:
        text += "\n\n" + "\n".join(_liste(karten_texte(masse.kohaerenz_3d)))
    return Abschnitt(Text(text + _saetze(bild)), bild)


def auto_mac(masse: Qualitaet | None) -> Abschnitt:
    """AutoMAC der gezeigten Schwingformen."""
    if masse is None:
        return _ohne_bild(KEINE_REFERENZ)
    if not masse.auto_mac.spitzen:
        return _ohne_bild(f"{KEINE_SPITZE} Deshalb gibt es keinen AutoMAC.")
    bild = zeichne_bild(
        lambda fig, am, gesamt, stil: zeichne_auto_mac(fig, am, stil, n_spitzen_gesamt=gesamt),
        masse.auto_mac,
        masse.n_spitzen_gesamt,
        "AutoMAC",
    )
    return Abschnitt(Text("AutoMAC der gezeigten Schwingformen." + _saetze(bild)), bild)


def formentabelle(masse: Qualitaet | None) -> Text:
    """Phasenkollinearität C je gezeigter Schwingform mit Zufallsniveau und Fußtext."""
    if masse is None:
        return Text(KEINE_REFERENZ)
    if not masse.formen:
        return Text(f"{KEINE_SPITZE} Deshalb gibt es keine Phasenkollinearität.")
    k = masse.formen[0].kollinearitaet
    niveau = zahl_signifikant_text(k.zufallsniveau, 2)
    fuss = (
        f"C = 1: alle Zeiger auf einer Geraden (stehende Form). Zufallsniveau 2/(N+1) = {niveau} "
        f"(N = {k.n_freiheitsgrade}). {FUSS_FORMEN}"
    )
    kopf = f"**Phasenkollinearität C, {len(masse.formen)} von {masse.n_spitzen_gesamt} Spitzen**"
    return Text(f"{kopf}\n\n{tabelle(KOPF_FORMEN, form_zeilen(masse.formen))}\n\n{maskiere(fuss)}")
