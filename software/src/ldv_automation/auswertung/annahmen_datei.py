r"""Annahmen und Status je Messdatei (FG-08 Abschnitte 3 bis 5 und 7).

:func:`annahmen_aus_messung` bildet aus dem Ergebnis des Lesers, den Messdaten und (falls
vorhanden) dem Messprotokoll der eigenen Software einen :class:`~.annahmen.Annahmen`-Satz, der
nur das als „bestätigt“ führt, was **an dieser Datei** belegt ist. Fehlt eine Angabe, wird sie
nicht ersetzt, sondern als unbekannt geführt (n_d unbekannt → Zufallsfehler NaN; Fenster
unbekannt → Bandwerte als obere Grenze).

Reihenfolge für das Fenster (FG-08 5.2): Messprotokoll mit passender SHA-256, Beispieldatei,
Angabe des Nutzers, sonst unbekannt.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .annahmen import (
    ANNAHME,
    STATUS_ACHSE_DATEI,
    STATUS_ACHSE_NICHT_PRUEFBAR,
    STATUS_ACHSE_WIDERSPRUCH,
    STATUS_AUS_DATEI,
    STATUS_BESTAETIGT_2026_11_02,
    STATUS_NICHT_LESBAR,
    STATUS_NUR_BEISPIELDATEI,
    Annahmen,
)
from .dateiangaben import (
    ARTEN_GEMITTELT,
    FENSTER_RECHTECK,
    FENSTER_TABELLE,
    FENSTER_UNBEKANNT,
    HINWEIS_ART_WIDERSPRUCH,
    SE_FAKTOR_MAX,
    STATUS_FENSTER_NUTZER,
    STATUS_FENSTER_PROTOKOLL,
    Achsprobe,
    Dateiangaben,
    Fensterangabe,
    fenster_aus_code,
    mittelungsregel,
)
from .daten import FloatArray, Messdaten
from .frf import h1_h2_kohaerenz
from .punktstatus import CODES_BESTAETIGT, ist_gueltig, offene_bits
from .svd_lesen import BAND_INFO_FEHLT, BAND_INFO_GEPRUEFT, BAND_INFO_WIDERSPRUCH

__all__ = [
    "BEISPIELDATEI_SHA256",
    "ENDUNG_PROTOKOLL",
    "Protokollangaben",
    "annahmen_aus_messung",
    "lies_protokollangaben",
    "protokoll_zur_messdatei",
    "protokollpfad",
]

BEISPIELDATEI_SHA256 = "7ef46262df0055f5a45470ae0fc5e6bde547624cdee6b5dc3838060a452e790b"
"""Einzige Datei, an der M1, M4 und das Rechteckfenster gegen PSV bestätigt sind (FG-08 5.2)."""

ENDUNG_PROTOKOLL = ".protokoll.json"
"""Endung des Messprotokolls neben der Messdatei (wie ``protokoll.ablage.ENDUNG_PROTOKOLL``;
die Auswertung importiert die Ablage nicht, Gleichheit ist getestet)."""

STATUS_M6_CODES = "bestätigt am 2026-11-02 (Codes 1 und 3)"
STATUS_M6_DOKU = "Annahme (Code laut Doku, in Datei nicht bestätigt)"
STATUS_M6_OFFEN = "offen (Statusbits mit ungeklärter Wirkung)"
STATUS_PROTOKOLL = "bestätigt (Messprotokoll)"
STATUS_PROTOKOLL_WIDERSPRUCH = "offen (Messprotokoll und Datei widersprechen sich)"
STATUS_MITTELUNG_WIDERSPRUCH = "offen (Mittelungsfeld widerspricht γ²)"
STATUS_N_D_EINGESTELLT = "Annahme (eingestellte Anzahl)"
STATUS_N_D_TEILWEISE = "Annahme (eingestellte Anzahl an {n} von {p} gültigen Punkten)"
STATUS_N_D_UNBEKANNT = "offen (keine Mittelungszahl je Punkt)"

HINWEIS_PROTOKOLL_SHA = "Messprotokoll ignoriert: SHA-256 der Messdatei fehlt oder passt nicht"
HINWEIS_PROTOKOLL_LESEN = "Messprotokoll nicht lesbar, ignoriert"
HINWEIS_PROTOKOLL_OHNE_FENSTER = (
    "Messprotokoll nennt für diese Dateikanäle keine bekannte Fensterfunktion "
    "(aktiver Kanal mit k<i>.name und k<i>.fensterfunktion im Schema der Software)"
)
HINWEIS_PROTOKOLL_FENSTER_MEHRDEUTIG = (
    "Messprotokoll nennt für diese Dateikanäle verschiedene Fensterfunktionen, die Zuordnung "
    "ist nicht eindeutig"
)
HINWEIS_STATUS_FEHLT = "Punktstatus nicht lesbar: alle Punkte ungeprüft verwendet"


@dataclass(frozen=True, kw_only=True, eq=False)
class Protokollangaben:
    """Am Gerät gelesene Einstellungen aus einem passenden Messprotokoll.

    Attributes
    ----------
    fenster_codes : Mapping[str, int]
        ``PTCWindowFunction`` je Kanalname des Protokolls (nur aktive Kanäle).
    mittelungsart, anzahl : int or None
        Mittelung laut Protokoll.
    ueberlappung_prozent : float or None
        Überlappung der Blöcke in %.
    """

    fenster_codes: Mapping[str, int] = field(default_factory=dict)
    mittelungsart: int | None = None
    anzahl: int | None = None
    ueberlappung_prozent: float | None = None


def protokollpfad(messdatei: Path) -> Path:
    """Pfad des Messprotokolls neben der Messdatei (``<name>.protokoll.json``)."""
    return messdatei.with_name(messdatei.stem + ENDUNG_PROTOKOLL)


def protokoll_zur_messdatei(
    messdatei: Path, sha256: str, protokoll: Path | None = None
) -> tuple[Protokollangaben | None, tuple[str, ...]]:
    """Angaben aus dem Messprotokoll einer Messdatei (gemeinsamer Weg aller Aufrufer).

    Parameters
    ----------
    messdatei : pathlib.Path
        Messdatei.
    sha256 : str
        SHA-256 der Messdatei.
    protokoll : pathlib.Path, optional
        Ausdrücklich gewähltes Protokoll; ohne Angabe :func:`protokollpfad`, falls vorhanden.

    Returns
    -------
    angaben : Protokollangaben or None
        ``None`` ohne (passendes, lesbares) Protokoll.
    hinweise : tuple of str
        Grund der Ablehnung; leer, wenn es kein Protokoll gibt oder es passt. Fehlende
        Fensterangaben je Dateikanal meldet erst :func:`annahmen_aus_messung`, die die
        Dateikanäle kennt.
    """
    beilage = protokollpfad(messdatei) if protokoll is None else protokoll
    if protokoll is None and not beilage.is_file():
        return None, ()
    angaben, meldung = lies_protokollangaben(beilage, sha256)
    return angaben, (meldung,) if meldung else ()


def _ganzzahl(wert: object) -> int | None:
    return wert if isinstance(wert, int) and not isinstance(wert, bool) else None


def _gruppe(gruppen: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    wert = gruppen.get(name)
    return wert if isinstance(wert, dict) else {}


def lies_protokollangaben(pfad: Path, sha256: str) -> tuple[Protokollangaben | None, str]:
    """Liest Fenster, Mittelung und Überlappung aus einem Messprotokoll (FG-08 5.2, Quelle 1).

    Parameters
    ----------
    pfad : pathlib.Path
        ``*.protokoll.json``.
    sha256 : str
        SHA-256 der Messdatei; das Protokoll gilt nur, wenn sein ``messdatei_sha256`` gleich ist.

    Returns
    -------
    angaben : Protokollangaben or None
        ``None``, wenn das Protokoll nicht lesbar ist oder zu einer anderen Datei gehört.
    hinweis : str
        Grund der Ablehnung (Dateiname und Fehlertext, ohne Ordner); sonst leer. Fehlt bei
        passendem Protokoll die Fensterangabe einzelner oder aller Kanäle, bleibt ``angaben``
        gesetzt (ohne diese Codes); der Hinweis je Dateikanal kommt aus
        :func:`annahmen_aus_messung`.
    """
    try:
        inhalt = json.loads(pfad.read_text(encoding="utf-8"))
    except OSError as exc:  # str(exc) enthielte den vollen Pfad (Hinweis steht im Export)
        return (
            None,
            f"{HINWEIS_PROTOKOLL_LESEN} ({pfad.name}: {exc.strerror or type(exc).__name__})",
        )
    except (ValueError, RecursionError) as exc:  # JSON-/Unicode-Fehler; zu tief geschachtelt
        return None, f"{HINWEIS_PROTOKOLL_LESEN} ({pfad.name}: {exc})"
    if not isinstance(inhalt, dict):
        return None, f"{HINWEIS_PROTOKOLL_LESEN} ({pfad.name}: kein Objekt)"
    soll = inhalt.get("messdatei_sha256")
    if not isinstance(soll, str) or soll.casefold() != sha256.casefold():
        return None, f"{HINWEIS_PROTOKOLL_SHA} ({pfad.name})"
    ist = inhalt.get("einstellungen_ist")
    gruppen = _gruppe(ist, "gruppen") if isinstance(ist, dict) else {}
    kanaele = _gruppe(gruppen, "kanaele")
    codes: dict[str, int] = {}
    for schluessel, name in kanaele.items():
        treffer = re.fullmatch(r"k(\d+)\.name", schluessel)
        if treffer is None or not isinstance(name, str):
            continue
        basis = f"k{treffer.group(1)}"
        code = _ganzzahl(kanaele.get(f"{basis}.fensterfunktion"))
        if kanaele.get(f"{basis}.aktiv") is True and code is not None:
            codes[name] = code
    mittelung = _gruppe(gruppen, "mittelung")
    roh = _gruppe(gruppen, "fft").get("ueberlappung_prozent")
    ueberlappung: float | None = None
    if isinstance(roh, int | float) and not isinstance(roh, bool):
        try:
            ueberlappung = float(roh)
        except OverflowError:  # ganze Zahl größer als float64
            ueberlappung = math.inf
        if not math.isfinite(ueberlappung):
            return None, f"{HINWEIS_PROTOKOLL_LESEN} ({pfad.name}: Überlappung keine endliche Zahl)"
    angaben = Protokollangaben(
        fenster_codes=codes,
        mittelungsart=_ganzzahl(mittelung.get("typ")),
        anzahl=_ganzzahl(mittelung.get("anzahl")),
        ueberlappung_prozent=ueberlappung,
    )
    return angaben, ""


def _protokollcodes(kanal: str, codes: Mapping[str, int]) -> set[int]:
    """Alle Fenstercodes, die das Protokoll einem Dateikanal zuordnet (leer, eindeutig, mehrere).

    Zuordnung der Namen (Protokolle vom 2026-11-23, Beispieldatei): „Vibrometer 3D“ → ``Vib X``,
    ``Vib Y``, ``Vib Z``; „Reference n“ → ``Refn``.
    """
    if kanal == "Vib" or kanal.startswith("Vib "):
        treffer = {c for name, c in codes.items() if name.startswith("Vibrometer")}
    else:
        nummer = re.fullmatch(r"Ref ?(\d+)", kanal)
        namen = () if nummer is None else (f"Reference {nummer[1]}", f"Referenz {nummer[1]}")
        treffer = {c for name, c in codes.items() if name in namen}
    return treffer


def _protokollcode(kanal: str, codes: Mapping[str, int]) -> int | None:
    """Fenstercode eines Dateikanals; ``None``, wenn das Protokoll ihn nicht eindeutig nennt."""
    treffer = _protokollcodes(kanal, codes)
    return next(iter(treffer)) if len(treffer) == 1 else None


def _fenster(
    kanaele: Sequence[str],
    sha256: str | None,
    protokoll: Protokollangaben | None,
    fenster_nutzer: int | None,
) -> dict[str, Fensterangabe]:
    """Fenster je Kanal nach der Reihenfolge FG-08 5.2."""
    ergebnis: dict[str, Fensterangabe] = {}
    for kanal in kanaele:
        code = None if protokoll is None else _protokollcode(kanal, protokoll.fenster_codes)
        if code in FENSTER_TABELLE:
            assert code is not None
            ergebnis[kanal] = fenster_aus_code(code, STATUS_FENSTER_PROTOKOLL)
        elif sha256 == BEISPIELDATEI_SHA256:
            ergebnis[kanal] = fenster_aus_code(FENSTER_RECHTECK, STATUS_BESTAETIGT_2026_11_02)
        elif fenster_nutzer is not None:
            ergebnis[kanal] = fenster_aus_code(fenster_nutzer, STATUS_FENSTER_NUTZER)
        else:
            ergebnis[kanal] = FENSTER_UNBEKANNT
    return ergebnis


def _status_fenster(fenster: Mapping[str, Fensterangabe]) -> str:
    """Status von M5 ``w_rbw``: ein unbestätigter Kanal lässt die Nummer offen."""
    texte = list(dict.fromkeys(f.status for f in fenster.values()))
    offen = [t for t in texte if not t.startswith("bestätigt")]
    return "; ".join(offen or texte) or ANNAHME


def _kohaerenz_abweichung(daten: Messdaten, gueltig: np.ndarray[Any, np.dtype[np.bool_]]) -> float:
    r""":math:`\max|\gamma^2 - 1|` über gültige Punkte und alle Paare, roh (FG-08 3.4)."""
    groesste = math.nan
    for (a, b), cp in daten.cp.items():
        _, _, g2 = h1_h2_kohaerenz(cp[gueltig], daten.ap[a][gueltig], daten.ap[b][gueltig])
        werte = np.abs(g2[~np.isnan(g2)] - 1.0)
        if werte.size:
            groesste = float(np.fmax(groesste, werte.max()))
    return groesste


def _w_dat(
    messung: object, daten: Messdaten, gueltig: np.ndarray[Any, np.dtype[np.bool_]]
) -> dict[str, tuple[float, float]]:
    r"""Kleinstes und größtes :math:`W_{\mathrm{dat},c}` je AP-Kanal (FG-08 5.4)."""
    ergebnis: dict[str, tuple[float, float]] = {}
    for band in getattr(messung, "baender", {}).values():
        titel = getattr(band, "titel", "")
        if len(band.kanaele) != 1 or not titel.startswith("AP "):
            continue
        kanal = band.kanaele[0][0]
        werte: FloatArray = np.asarray(band.werte, dtype=np.float64)
        if kanal not in daten.ap or werte.shape != gueltig.shape:
            continue
        nutzbar = gueltig & np.isfinite(werte) & (werte > 0)
        summe = daten.ap[kanal][nutzbar].sum(axis=1)
        verhaeltnis = summe / 2.0 / werte[nutzbar]
        verhaeltnis = verhaeltnis[np.isfinite(verhaeltnis)]
        if verhaeltnis.size:
            ergebnis[kanal] = (float(verhaeltnis.min()), float(verhaeltnis.max()))
    return ergebnis


def _feld(messung: object, name: str) -> tuple[int, ...] | None:
    felder = getattr(getattr(messung, "punkte", None), "statusfelder", None) or {}
    if name not in felder:
        return None
    return tuple(int(v) for v in felder[name])


def _status_n_d(
    art: int | None, n_set: int | None, zaehler: Sequence[int] | None, gueltig: Sequence[bool]
) -> str:
    """Status von M5 ``n_d`` (FG-08 3.3, Abschnitt 7) nach den gültigen Punkten.

    Nur ein verwendetes Zählfeld ist „aus Datei gelesen“; fehlt es oder wurde es durch die
    eingestellte Anzahl ersetzt, ist :math:`n_d` eine Annahme.
    """
    if art is None or n_set is None:
        return STATUS_NICHT_LESBAR
    if art not in ARTEN_GEMITTELT:  # n_d = 1 folgt aus der Mittelungsart
        return STATUS_AUS_DATEI
    if zaehler is None:
        return STATUS_N_D_EINGESTELLT
    werte = [m for m, g in zip(zaehler, gueltig, strict=True) if g]
    if all(m <= 0 for m in werte):
        return STATUS_N_D_UNBEKANNT
    ersetzt = sum(m > SE_FAKTOR_MAX * n_set for m in werte)
    if not ersetzt:
        return STATUS_AUS_DATEI
    if ersetzt == len(werte):
        return STATUS_N_D_EINGESTELLT
    return STATUS_N_D_TEILWEISE.format(n=ersetzt, p=len(werte))


def _status_m6(codes: Sequence[int] | None) -> str:
    if codes is None or any(c < 0 for c in codes):
        return STATUS_NICHT_LESBAR
    if any(offene_bits(c) for c in codes):
        return STATUS_M6_OFFEN
    return STATUS_M6_CODES if set(codes) <= CODES_BESTAETIGT else STATUS_M6_DOKU


def annahmen_aus_messung(
    messung: object,
    daten: Messdaten,
    *,
    protokoll: Protokollangaben | None = None,
    fenster_nutzer: int | None = None,
    hinweise: Sequence[str] = (),
) -> Annahmen:
    """Annahmensatz mit Werten und Status dieser Datei (FG-08 Abschnitt 7).

    Parameters
    ----------
    messung : SvdMessung
        Ergebnis des Lesers. Fehlende Angaben (``mittelung``, ``punkte.statusfelder``,
        ``band_info``, Bandwerte) gelten als nicht lesbar.
    daten : Messdaten
        Daraus gebildete Eingangsdaten; ihre SHA-256 entscheidet über den Status der
        Beispieldatei.
    protokoll : Protokollangaben, optional
        Angaben aus dem **passenden** Messprotokoll (:func:`lies_protokollangaben`).
    fenster_nutzer : int, optional
        Fenstercode laut Nutzer für alle Kanäle (nicht „bestätigt“).
    hinweise : sequence of str
        Zusätzliche Meldungen, z. B. zu einem abgelehnten Protokoll.

    Raises
    ------
    ValueError
        Bei unbekanntem ``fenster_nutzer`` oder Punktfeldern falscher Länge.
    """
    p = daten.anzahl_punkte
    sha = None if daten.herkunft is None else daten.herkunft.sha256
    ist_beispiel = sha == BEISPIELDATEI_SHA256
    meldungen = list(hinweise)

    codes = _feld(messung, "feld_04")
    if codes is None:
        gueltig = None
        maske = np.ones(p, dtype=np.bool_)
        meldungen.append(HINWEIS_STATUS_FEHLT)
    else:
        if len(codes) != p:
            raise ValueError(f"{len(codes)} Statuswerte, erwartet {p}")
        gueltig = tuple(ist_gueltig(c) for c in codes)
        maske = np.asarray(gueltig, dtype=np.bool_)

    mittelung = getattr(messung, "mittelung", None)
    art = None if mittelung is None else int(mittelung.typ)
    n_set = None if mittelung is None else int(mittelung.anzahl)
    zaehler = _feld(messung, "feld_3c")
    abweichung = _kohaerenz_abweichung(daten, maske)
    n_d, texte = mittelungsregel(art, n_set, zaehler, p, abweichung, gueltig)
    meldungen.extend(texte)

    status_mittelung = STATUS_NICHT_LESBAR if art is None else STATUS_AUS_DATEI
    if art is not None and protokoll is not None and protokoll.mittelungsart is not None:
        gleich = protokoll.mittelungsart == art and protokoll.anzahl == n_set
        status_mittelung = STATUS_PROTOKOLL if gleich else STATUS_PROTOKOLL_WIDERSPRUCH
        if not gleich:
            meldungen.append(
                f"Mittelung laut Messprotokoll Typ {protokoll.mittelungsart}, Anzahl "
                f"{protokoll.anzahl}; laut Datei Typ {art}, Anzahl {n_set} (Datei verwendet)"
            )
    status_n_d = _status_n_d(art, n_set, zaehler, maske.tolist())
    if HINWEIS_ART_WIDERSPRUCH in texte:
        status_n_d = status_mittelung = STATUS_MITTELUNG_WIDERSPRUCH

    band_info = str(getattr(messung, "band_info", BAND_INFO_FEHLT))
    achse: Achsprobe = "nicht_pruefbar"
    status_achse = STATUS_ACHSE_NICHT_PRUEFBAR
    if band_info == BAND_INFO_GEPRUEFT:
        achse, status_achse = "geprueft", STATUS_ACHSE_DATEI
    elif band_info == BAND_INFO_WIDERSPRUCH:
        achse, status_achse = "widerspruch", STATUS_ACHSE_WIDERSPRUCH

    kanaele = list(dict.fromkeys([*daten.ap, *daten.betrag, *(k for q in daten.cp for k in q)]))
    fenster = _fenster(kanaele, sha, protokoll, fenster_nutzer)
    if protokoll is not None:
        # Je Dateikanal: ein passendes Protokoll, das für diesen Kanal keinen bekannten Code
        # nennt (Kanal fehlt oder inaktiv, Feld ``None``, Namen des Simulators oder „Vib 1“,
        # Code außerhalb der Tabelle), wird gemeldet. Der Hinweis betrifft nur das Protokoll;
        # das Fenster kann danach noch Beispieldatei oder Nutzerangabe festlegen.
        mehrdeutig = [k for k in kanaele if len(_protokollcodes(k, protokoll.fenster_codes)) > 1]
        ohne = [
            k
            for k in kanaele
            if k not in mehrdeutig
            and _protokollcode(k, protokoll.fenster_codes) not in FENSTER_TABELLE
        ]
        if ohne:
            meldungen.append(f"{HINWEIS_PROTOKOLL_OHNE_FENSTER}: {', '.join(ohne)}")
        if mehrdeutig:
            meldungen.append(f"{HINWEIS_PROTOKOLL_FENSTER_MEHRDEUTIG}: {', '.join(mehrdeutig)}")
    status_beispiel = STATUS_BESTAETIGT_2026_11_02 if ist_beispiel else STATUS_NUR_BEISPIELDATEI
    datei = Dateiangaben(
        mittelungsart=art,
        n_set=n_set,
        m_je_punkt=zaehler,
        punktstatus=codes,
        kohaerenz_abweichung=abweichung,
        achsprobe=achse,
        achsprobe_text=band_info,
        fenster=fenster,
        w_dat=_w_dat(messung, daten, maske),
        ueberlappung_prozent=None if protokoll is None else protokoll.ueberlappung_prozent,
        hinweise=tuple(meldungen),
    )
    return Annahmen(
        n_d=n_d,
        gueltig=gueltig,
        w_rbw=datei.w_rbw_gemeinsam,
        datei=datei,
        status_parameter={
            ("M1", "konjugieren"): status_beispiel,
            ("M2", "k0"): status_achse,
            ("M4", "skalierung"): status_beispiel,
            ("M5", "mittelung"): status_mittelung,
            ("M5", "n_d"): status_n_d,
            ("M5", "w_rbw"): _status_fenster(fenster),
            ("M6", "gueltig"): _status_m6(codes),
        },
    )
