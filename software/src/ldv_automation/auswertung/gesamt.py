r"""Gesamtauswertung einer Messung nach FG-02 (Stufe 1).

:func:`werte_aus` führt für alle Kanalpaare mit Kreuzspektrum die Auswertungen 3.1 bis 3.5,
3.8 und 3.9 aus, bildet die Punktmittel (3.2), auf Wunsch eine Betriebsschwingform (3.6)
und die Plausibilitätsprüfungen P-01 bis P-13 (Abschnitt 4, FG-08).

Festlegungen dieser Umsetzung (im Bericht W5-1 als Annahmen geführt):

- Die Spitzensuche läuft auf dem PSV-konformen Betragsmittel :math:`M^\mathrm{Betrag}` von
  |H1| mit dem arithmetischen Punktmittel von γ² als Kohärenz.
- Bandwerte werden je Punkt ``(P,)`` und für die Punktmittelkurve (Betragsmittel bzw.
  arithmetisches Mittel bei AP) gebildet.
- P-07 und P-09 laufen je Kanalpaar; P-08 nur für das konfigurierte Antriebspunkt-Paar.
- M1 einer neuen Datei gilt erst nach bestandener P-07 als bestätigt (FG-08 Abschnitt 7). Der
  Status steht in ``Auswertung.annahmen``/``annahmen_liste`` und in den Annahmenlisten aller
  Teilergebnisse; die vor P-07 gebildeten (Kanalpaare, Punktmittel) werden nachgezogen. Ein
  ``fehler`` in P-07 nimmt jede Bestätigung von M1 zurück. :func:`werte_paar_aus` allein (ohne
  P-07) führt M1 mit dem Status der übergebenen Annahmen.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, fields, replace

import numpy as np

from .annahmen import (
    STATUS_ACHSE_WIDERSPRUCH,
    STATUS_NUR_BEISPIELDATEI,
    STATUS_P07,
    STATUS_P07_WIDERSPRUCH,
    AnnahmeEintrag,
    Annahmen,
    Schwellen,
    ist_status_bestaetigt,
)
from .baender import Bandwert, band_amplitude, band_ap, band_frf
from .daten import Messdaten, Paardaten, bereite_paar, einheit_quadrat
from .frf import FrfErgebnis, berechne_frf
from .lokal_ks import LokalesKs, drehe_nach_lokal
from .mittel import Punktmittel, punktmittel_arithmetisch, punktmittel_betrag
from .plausibilitaet import (
    Antriebsart,
    Pruefergebnis,
    nicht_pruefbar,
    p05_kohaerenz,
    p07_phasensinn,
    p08_passivitaet,
    p09_referenzstabilitaet,
    p10_punktstatus,
    p11_annahmen,
    p12_mittelung,
    p13_fenster,
    pruefe_eingang,
    sortiere,
)
from .schwingform import Quelle, Schwingform, betriebsschwingform
from .spektren import Spektren, spektren_kanal, spektren_paar, spektrum_leistung, staple_3d
from .spitzen import Spitzenergebnis, suche_spitzen

#: Komponentenreihenfolge der 3D-Größen (FG-02 2.5).
KOMPONENTEN_3D: tuple[str, str, str] = ("Vib X", "Vib Y", "Vib Z")


@dataclass(frozen=True, kw_only=True, eq=False)
class PaarAuswertung:
    """Auswertung eines Kanalpaars a/b.

    Attributes
    ----------
    paar : Paardaten
        Vorverarbeitete Eingangsgrößen.
    spektren : Spektren
        ``spektrum_kohaerent`` und ``spektrum_leistung`` der Antwort.
    frf : FrfErgebnis
        H1, H2, γ², Zufallsfehler, Maske, Gewichte.
    mittel_h1, mittel_h2 : Punktmittel
        Betrags- und quadratisches Mittel von |H1| bzw. |H2|.
    mittel_kohaerenz : Punktmittel
        Arithmetisches Mittel von γ².
    mittel_spektrum_kohaerent, mittel_spektrum_leistung : Punktmittel
        Punktmittel von |CPH| und √AP.
    spitzen : Spitzenergebnis
        Spitzen auf dem Betragsmittel von |H1|.
    """

    paar: Paardaten
    spektren: Spektren
    frf: FrfErgebnis
    mittel_h1: Punktmittel
    mittel_h2: Punktmittel
    mittel_kohaerenz: Punktmittel
    mittel_spektrum_kohaerent: Punktmittel
    mittel_spektrum_leistung: Punktmittel
    spitzen: Spitzenergebnis


@dataclass(frozen=True, kw_only=True, eq=False)
class Auswertung:
    """Gesamtergebnis einer Messung.

    Attributes
    ----------
    daten : Messdaten
        Eingangsdaten (roh).
    annahmen : Annahmen
        Verwendete Annahmen.
    schwellen : Schwellen
        Verwendete Schwellen.
    paare : dict
        Auswertung je Paar ``(a, b)``.
    kanaele : dict
        Spektren der Kanäle ohne Kreuzspektrum (nur √AP, FG-02 3.1 „ohne Referenz“).
    mittel_ap, mittel_betrag : dict
        Arithmetisches Punktmittel von AP bzw. Betragsmittel von ABS je Kanal.
    baender : tuple of Bandwert
        Bandwerte für die angeforderten Bänder.
    schwingform : Schwingform or None
        Betriebsschwingform, falls angefordert.
    pruefungen : tuple of Pruefergebnis
        P-01 bis P-11.
    annahmen_liste : tuple of AnnahmeEintrag
        Geltende Annahmen (P-11).
    """

    daten: Messdaten
    annahmen: Annahmen
    schwellen: Schwellen
    paare: dict[tuple[str, str], PaarAuswertung]
    kanaele: dict[str, Spektren]
    mittel_ap: dict[str, Punktmittel]
    mittel_betrag: dict[str, Punktmittel]
    baender: tuple[Bandwert, ...]
    schwingform: Schwingform | None
    pruefungen: tuple[Pruefergebnis, ...]
    annahmen_liste: tuple[AnnahmeEintrag, ...]


def werte_paar_aus(paar: Paardaten, schwellen: Schwellen, annahmen: Annahmen) -> PaarAuswertung:
    """Spektren, FRF, Punktmittel und Spitzensuche eines Paars."""
    frf = berechne_frf(paar, schwellen)
    name = paar.bezeichnung
    g = paar.gueltig
    m_h1 = punktmittel_betrag(
        frf.h1, g, groesse=f"|{frf.bezeichnung_h1}| {name}", einheit=frf.einheit, annahmen=annahmen
    )
    m_g2 = punktmittel_arithmetisch(
        frf.kohaerenz, g, groesse=f"γ² {name}", einheit="1", annahmen=annahmen
    )
    assert m_h1.mittel_betrag is not None and m_g2.mittel_arithmetisch is not None
    spitzen = suche_spitzen(
        paar.frequenz_hz,
        m_h1.mittel_betrag,
        kohaerenz=m_g2.mittel_arithmetisch,
        schwellen=schwellen,
        annahmen=annahmen,
        groesse=f"Betragsmittel |{frf.bezeichnung_h1}| {name}",
        einheit=frf.einheit,
    )
    return PaarAuswertung(
        paar=paar,
        spektren=spektren_paar(paar),
        frf=frf,
        mittel_h1=m_h1,
        mittel_h2=punktmittel_betrag(
            frf.h2, g, groesse=f"|H2| {name}", einheit=frf.einheit, annahmen=annahmen
        ),
        mittel_kohaerenz=m_g2,
        mittel_spektrum_kohaerent=punktmittel_betrag(
            paar.cph,
            g,
            groesse=f"spektrum_kohaerent {name}",
            einheit=paar.einheit_antwort,
            annahmen=annahmen,
        ),
        mittel_spektrum_leistung=punktmittel_betrag(
            spektrum_leistung(paar.ap_antwort),
            g,
            groesse=f"spektrum_leistung {paar.antwort}",
            einheit=paar.einheit_antwort,
            annahmen=annahmen,
        ),
        spitzen=spitzen,
    )


def _baender(
    daten: Messdaten,
    paare: dict[tuple[str, str], PaarAuswertung],
    mittel_ap: dict[str, Punktmittel],
    grenzen: Sequence[tuple[float, float]],
    annahmen: Annahmen,
) -> tuple[Bandwert, ...]:
    f = daten.frequenz_hz
    df = daten.delta_f_hz
    werte: list[Bandwert] = []
    for f_u, f_o in grenzen:
        for (a, b), pa in paare.items():
            name = f"{a}/{b}"
            assert pa.mittel_h1.mittel_betrag is not None
            assert pa.mittel_spektrum_kohaerent.mittel_betrag is not None
            for wert, bezug, mittel in (
                (pa.frf.h1, f"|{pa.frf.bezeichnung_h1}| {name} je Punkt", False),
                (
                    pa.mittel_h1.mittel_betrag,
                    f"|{pa.frf.bezeichnung_h1}| {name} Betragsmittel",
                    True,
                ),
            ):
                werte.append(
                    replace(
                        band_frf(
                            wert,
                            f,
                            f_u,
                            f_o,
                            annahmen=annahmen,
                            delta_f_hz=df,
                            bezug=bezug,
                            einheit=pa.frf.einheit,
                        ),
                        art="frf",
                        kanal=name,
                        mittel=mittel,
                    )
                )
            for wert, bezug, mittel in (
                (pa.paar.cph, f"spektrum_kohaerent {name} je Punkt", False),
                (
                    pa.mittel_spektrum_kohaerent.mittel_betrag,
                    f"spektrum_kohaerent {name} Betragsmittel",
                    True,
                ),
            ):
                werte.append(
                    replace(
                        band_amplitude(
                            wert,
                            f,
                            f_u,
                            f_o,
                            annahmen=annahmen,
                            delta_f_hz=df,
                            bezug=bezug,
                            einheit=pa.paar.einheit_antwort,
                            kanal=a,
                        ),
                        art="spektrum_kohaerent",
                        kanal=name,
                        mittel=mittel,
                    )
                )
        for kanal, ap in daten.ap.items():
            einheit = daten.einheiten[kanal]  # Kanaleinheit [a]; Art je Ausgabe im Bandwert
            m = mittel_ap[kanal].mittel_arithmetisch
            assert m is not None
            for feld, bezug, mittel in (
                (ap, f"AP {kanal} je Punkt", False),
                (m, f"AP {kanal} Punktmittel", True),
            ):
                werte.append(
                    replace(
                        band_ap(
                            feld,
                            f,
                            f_u,
                            f_o,
                            annahmen=annahmen,
                            delta_f_hz=df,
                            bezug=bezug,
                            einheit=einheit,
                            kanal=kanal,
                        ),
                        art="ap",
                        kanal=kanal,
                        mittel=mittel,
                    )
                )
        for kanal, betrag in daten.betrag.items():
            werte.append(
                replace(
                    band_amplitude(
                        betrag,
                        f,
                        f_u,
                        f_o,
                        annahmen=annahmen,
                        delta_f_hz=df,
                        bezug=f"ABS {kanal} je Punkt",
                        einheit=daten.einheiten[kanal],
                        kanal=kanal,
                    ),
                    art="abs",
                    kanal=kanal,
                )
            )
    return tuple(werte)


def berechne_baender(
    daten: Messdaten,
    paare: dict[tuple[str, str], PaarAuswertung],
    mittel_ap: dict[str, Punktmittel],
    grenzen: Sequence[tuple[float, float]],
    annahmen: Annahmen | None = None,
) -> tuple[Bandwert, ...]:
    """Band-Effektivwerte (FG-02 3.8) für vorhandene Paar-Auswertungen, ohne :func:`werte_aus`.

    Öffentlicher Wrapper um dieselbe Rechnung, die :func:`werte_aus` für ``baender`` ausführt;
    die Oberfläche kann damit Bänder aus bereits berechneten Paaren bilden (Bänder sind billig,
    die Plausibilitätsprüfung ist der teure Teil).

    Parameters
    ----------
    daten : Messdaten
        Eingangsdaten.
    paare : dict
        Paar-Auswertungen je ``(Antwort, Referenz)``, z. B. aus :func:`werte_paar_aus`.
    mittel_ap : dict
        Arithmetische Punktmittel von AP je Kanal (Schlüssel wie ``daten.ap``).
    grenzen : sequence of tuple of float
        Bandgrenzen ``(f_u, f_o)`` in Hz.
    annahmen : Annahmen, optional
        Voreinstellung wie in :func:`werte_aus`.
    """
    annahmen = annahmen if annahmen is not None else Annahmen()
    return _baender(daten, paare, mittel_ap, grenzen, annahmen)


def schwingform_aus(
    daten: Messdaten,
    f_wahl_hz: float,
    *,
    referenz: str = "Ref1",
    quelle: Quelle = "cph",
    komponenten: tuple[str, str, str] = KOMPONENTEN_3D,
    annahmen: Annahmen | None = None,
    ks: LokalesKs | None = None,
) -> Schwingform:
    r"""Betriebsschwingform der Komponenten X, Y, Z bei ``f_wahl_hz`` (FG-02 3.6).

    Mit gültiger Phase und vorhandenen Kreuzspektren aller Komponenten zur ``referenz``:
    komplexe Amplitude aus CPH (``quelle="cph"``) oder H1 (``quelle="h1"``), beide mit
    :math:`s_a s_b` und Konjugation. Sonst nur √AP mit ``phase_gueltig = False``.

    Mit ``ks`` (R-070, FG-06) werden die komplexen Komponenten je Linie vor der Auswertung nach
    :math:`\hat v' = R\,D\,\hat v` ins lokale KS gedreht; ``betrag``, ``amplitude`` und die
    Bahnellipse gelten dann für x', y', z' (Beträge der Ellipse sind invariant). Ohne ``ks``
    (Voreinstellung) ändert sich nichts. Die Hinweise und Annahmen (M12, M13) des KS kommen zu
    denen der Schwingform.

    Raises
    ------
    ValueError
        Fehlende Komponenten; mit ``ks`` zusätzlich ``komponenten != KOMPONENTEN_3D`` (Reihenfolge
        X, Y, Z zwingend), ohne gültige Phase oder ohne Kreuzspektren
        aller Komponenten (nur √AP ist nicht transformierbar, FG-06 6).
    """
    annahmen = annahmen if annahmen is not None else Annahmen()
    if ks is not None and komponenten != KOMPONENTEN_3D:
        raise ValueError(
            f"lokales KS braucht die Komponenten in der Reihenfolge {KOMPONENTEN_3D} (X, Y, Z), "
            f"erhalten: {komponenten}"
        )
    fehlend = [c for c in komponenten if c not in daten.ap]
    if fehlend:
        raise ValueError(f"Schwingform: Komponenten {fehlend} fehlen in den Messdaten")
    f = daten.frequenz_hz
    mit_phase = daten.phase_gueltig and all((c, referenz) in daten.cp for c in komponenten)
    if mit_phase:
        paare = [bereite_paar(daten, c, referenz, annahmen) for c in komponenten]
        if quelle == "h1":
            felder = [berechne_frf(p).h1 for p in paare]
            einheit = paare[0].einheit_frf
        else:
            felder = [p.cph for p in paare]
            einheit = paare[0].einheit_antwort
        amplitude_3d = staple_3d(*felder)
        if ks is not None:
            amplitude_3d = drehe_nach_lokal(amplitude_3d, ks, achse=1)
        sf = betriebsschwingform(
            f,
            f_wahl_hz,
            amplitude_3d=amplitude_3d,
            phase_gueltig=True,
            quelle=quelle,
            referenz=referenz,
            einheit=einheit,
            delta_f_hz=daten.delta_f_hz,
            annahmen=annahmen,
        )
        if ks is None:
            return sf
        return replace(
            sf, hinweise=(*sf.hinweise, *ks.hinweise), annahmen=(*sf.annahmen, *ks.annahmen)
        )
    if ks is not None:
        raise ValueError(
            "lokales KS braucht eine gültige Phase und Kreuzspektren aller Komponenten: "
            "√AP ist nicht transformierbar"
        )
    leistung = staple_3d(*(spektrum_leistung(daten.ap[c]) for c in komponenten))
    return betriebsschwingform(
        f,
        f_wahl_hz,
        leistung_3d=leistung,
        phase_gueltig=False,
        einheit=daten.einheiten[komponenten[0]],
        delta_f_hz=daten.delta_f_hz,
        annahmen=annahmen,
    )


def _status_nach_pruefung(annahmen: Annahmen, pruefungen: Sequence[Pruefergebnis]) -> Annahmen:
    """Status von M1 und M2 nach P-07 und P-06 (FG-08 Abschnitt 7).

    Ein ``fehler`` in P-07 nimmt jede Bestätigung von M1 zurück (Beispieldatei mit
    ``konjugieren=True``, Voreinstellung, ausdrücklich gesetzter Status). Nur mit Dateiangaben:
    M1 wird bestätigt, wenn P-07 an mindestens einem Paar ``ok`` und an keinem ``warnung`` oder
    ``fehler`` ist; bei einem Fehler in P-06 ist M2 offen. Ein ausdrücklich gesetzter Status von
    M2 wird dabei wie bei M1 zurückgenommen (auch ohne Dateiangaben).
    """
    p07 = {e.status for e in pruefungen if e.id == "P-07"}
    p06_fehler = any(e.id == "P-06" and e.status == "fehler" for e in pruefungen)
    if "fehler" in p07 and ist_status_bestaetigt(annahmen.status_von("M1", "konjugieren")):
        annahmen = replace(
            annahmen,
            status={nr: s for nr, s in annahmen.status.items() if nr != "M1"},
            status_parameter={
                **annahmen.status_parameter,
                ("M1", "konjugieren"): STATUS_P07_WIDERSPRUCH,
            },
        )
    if p06_fehler and ist_status_bestaetigt(annahmen.status_von("M2", "k0")):
        annahmen = replace(
            annahmen,
            status={nr: s for nr, s in annahmen.status.items() if nr != "M2"},
            status_parameter={
                **annahmen.status_parameter,
                ("M2", "k0"): STATUS_ACHSE_WIDERSPRUCH,
            },
        )
    if annahmen.datei is None:
        return annahmen
    neu = dict(annahmen.status_parameter)
    if (
        neu.get(("M1", "konjugieren")) == STATUS_NUR_BEISPIELDATEI
        and "ok" in p07
        and not p07 & {"warnung", "fehler"}
    ):
        neu[("M1", "konjugieren")] = STATUS_P07
    if p06_fehler:
        neu[("M2", "k0")] = STATUS_ACHSE_WIDERSPRUCH
    return replace(annahmen, status_parameter=neu)


def _paar_mit_liste(pa: PaarAuswertung, liste: tuple[AnnahmeEintrag, ...]) -> PaarAuswertung:
    """Kanalpaar mit der Annahmenliste ``liste`` in allen Teilergebnissen (Zahlen unverändert)."""
    return replace(pa, **{f.name: replace(getattr(pa, f.name), annahmen=liste) for f in fields(pa)})


def werte_aus(
    daten: Messdaten,
    *,
    annahmen: Annahmen | None = None,
    schwellen: Schwellen | None = None,
    antriebspunkt: tuple[str, str, Antriebsart] | None = None,
    baender: Sequence[tuple[float, float]] = (),
    f_schwingform_hz: float | None = None,
    schwingform_referenz: str = "Ref1",
    schwingform_quelle: Quelle = "cph",
) -> Auswertung:
    """Wertet eine Messung nach FG-02 Stufe 1 aus.

    Parameters
    ----------
    daten : Messdaten
        Eingangsdaten.
    annahmen : Annahmen, optional
        M1–M11. Für eine Messdatei ``Geladen.annahmen`` übergeben (FG-08); ohne Angabe gelten
        die Voreinstellungen aus FG-02 **ohne** Bezug zur Datei (n_d = 7, Rechteck).
    schwellen : Schwellen, optional
        Freigegebene Schwellen.
    antriebspunkt : tuple, optional
        ``(antwort, referenz, art)`` für P-08, z. B. ``("Ref2", "Ref1", "akzeleranz")``.
    baender : sequence of tuple of float
        Bandgrenzen ``(f_u, f_o)`` in Hz.
    f_schwingform_hz : float, optional
        Frequenz der Betriebsschwingform; ``None`` = keine.
    schwingform_referenz, schwingform_quelle
        Referenz und Quelle der Schwingform.

    Returns
    -------
    Auswertung
    """
    annahmen = annahmen if annahmen is not None else Annahmen()
    schwellen = schwellen if schwellen is not None else Schwellen()
    p = daten.anzahl_punkte
    gueltig = annahmen.gueltig_je_punkt(p)
    paare: dict[tuple[str, str], PaarAuswertung] = {}
    for a, b in daten.cp:
        paare[(a, b)] = werte_paar_aus(bereite_paar(daten, a, b, annahmen), schwellen, annahmen)
    mit_kreuzspektrum = {k for paar in daten.cp for k in paar}
    kanaele = {
        k: spektren_kanal(daten, k, annahmen) for k in daten.ap if k not in mit_kreuzspektrum
    }
    mittel_ap = {
        k: punktmittel_arithmetisch(
            v,
            gueltig,
            groesse=f"AP {k}",
            einheit=einheit_quadrat(daten.einheiten[k]),
            annahmen=annahmen,
        )
        for k, v in daten.ap.items()
    }
    mittel_betrag = {
        k: punktmittel_betrag(
            v, gueltig, groesse=f"ABS {k}", einheit=daten.einheiten[k], annahmen=annahmen
        )
        for k, v in daten.betrag.items()
    }
    pruefungen = pruefe_eingang(daten, schwellen, annahmen)
    for (a, b), pa in paare.items():
        name = f"{a}/{b}"
        pruefungen.append(p05_kohaerenz(pa.frf, schwellen))
        pruefungen.append(
            p07_phasensinn(daten.frequenz_hz, pa.frf.h1, pa.frf.kohaerenz, schwellen, gueltig, name)
        )
        pruefungen.append(
            p09_referenzstabilitaet(pa.paar.ap_referenz, pa.frf.kohaerenz, schwellen, gueltig, name)
        )
    if not paare:
        for pid in ("P-05", "P-07", "P-09"):
            pruefungen.append(nicht_pruefbar(pid, "keine Kreuzspektren (keine Referenz)"))
    if antriebspunkt is None:
        pruefungen.append(nicht_pruefbar("P-08", "kein Antriebspunkt-Paar konfiguriert"))
    else:
        a, b, art = antriebspunkt
        if (a, b) not in paare:
            raise ValueError(f"Antriebspunkt-Paar {a}/{b} hat kein Kreuzspektrum")
        frf = paare[(a, b)].frf
        pruefungen.append(
            p08_passivitaet(
                daten.frequenz_hz,
                frf.h1,
                frf.kohaerenz,
                art,
                schwellen,
                gueltig,
                f"{a}/{b} ({art})",
            )
        )
    annahmen = _status_nach_pruefung(annahmen, pruefungen)
    liste = annahmen.eintraege()  # Teilergebnisse von vor P-06/P-07 nachziehen
    paare = {k: _paar_mit_liste(pa, liste) for k, pa in paare.items()}
    kanaele = {k: replace(v, annahmen=liste) for k, v in kanaele.items()}
    mittel_ap = {k: replace(v, annahmen=liste) for k, v in mittel_ap.items()}
    mittel_betrag = {k: replace(v, annahmen=liste) for k, v in mittel_betrag.items()}
    pruefungen.append(p10_punktstatus(annahmen, p))
    pruefungen.append(p11_annahmen(annahmen))
    pruefungen.append(p12_mittelung(annahmen))
    pruefungen.append(p13_fenster(annahmen))
    schwingform = (
        None
        if f_schwingform_hz is None
        else schwingform_aus(
            daten,
            f_schwingform_hz,
            referenz=schwingform_referenz,
            quelle=schwingform_quelle,
            annahmen=annahmen,
        )
    )
    return Auswertung(
        daten=daten,
        annahmen=annahmen,
        schwellen=schwellen,
        paare=paare,
        kanaele=kanaele,
        mittel_ap=mittel_ap,
        mittel_betrag=mittel_betrag,
        baender=_baender(daten, paare, mittel_ap, baender, annahmen),
        schwingform=schwingform,
        pruefungen=sortiere(pruefungen),
        annahmen_liste=liste,
    )


def hoechste_spitze(ergebnis: Spitzenergebnis) -> float | None:
    """Frequenz der höchsten Spitze in Hz oder ``None`` ohne Spitzen."""
    if not ergebnis.spitzen:
        return None
    hoehen = np.array([s.hoehe for s in ergebnis.spitzen])
    return ergebnis.spitzen[int(np.argmax(hoehen))].f_sp_hz
