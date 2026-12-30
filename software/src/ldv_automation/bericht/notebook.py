"""Bericht erzeugen: Zellen bauen, ausführen, als Notebook (nbformat 4.5) schreiben (R-074).

Das Notebook ist JSON und wird mit der Standardbibliothek geschrieben. Die Zellen laufen beim
Erzeugen im selben Prozess in einem eigenen Namensraum, von oben nach unten wie in Jupyter; der
Wert des letzten Ausdrucks wird eingebettet. Fremddaten (Pfad, Prüfsumme, Kanalnamen) stehen im
Code ausschließlich als ``repr()``-Literal.
"""

from __future__ import annotations

import ast
import base64
import json
import os
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from ldv_automation.auswertung.export import sha256_datei
from ldv_automation.auswertung.laden import LadeFehler
from ldv_automation.auswertung.plausibilitaet import Antriebsart
from ldv_automation.protokoll.version import BuildInfo, ermittle_build_info

__all__ = [
    "FORMAT",
    "FORMAT_VERSION",
    "FORMEN_MAX",
    "BerichtAngaben",
    "BerichtErgebnis",
    "BerichtFehler",
    "Zelle",
    "baue_zellen",
    "erzeuge_bericht",
    "erzeuge_berichte",
    "schreibe_notebook",
]

FORMAT = "ldv_automation.bericht"
FORMAT_VERSION = 1
ENDUNG = ".ipynb"
FORMEN_MAX = 6
"""Voreinstellung: So viele Schwingformen (höchste Spitzen) zeigt der Bericht."""

Antriebspunkt = tuple[str, str, Antriebsart]


class BerichtFehler(Exception):  # noqa: N818  (fachlicher Name)
    """Ein Abschnitt des Berichts ließ sich nicht berechnen; es wurde keine Datei geschrieben."""


@dataclass(frozen=True, kw_only=True)
class BerichtAngaben:
    """Angaben, die in die Zellen eingehen.

    Attributes
    ----------
    messdatei, sha256 : str
        Ort und Prüfsumme der Messdatei.
    software : str
        Version und Git-Hash der erzeugenden Software (Anzeigetext).
    erstellt : datetime
        Zeitpunkt des Erzeugens.
    antriebspunkt : tuple or None
        Treibpunkt für P-08; ``None`` = automatisch.
    formen_max : int
        Höchstzahl der Schwingformen.
    """

    messdatei: str
    sha256: str
    software: str
    erstellt: datetime
    antriebspunkt: Antriebspunkt | None = None
    formen_max: int = FORMEN_MAX


@dataclass(frozen=True)
class Zelle:
    """Eine Notebook-Zelle; ``titel`` benennt den Abschnitt in Fehlermeldungen."""

    art: Literal["markdown", "code"]
    quelle: str
    titel: str


@dataclass(frozen=True, kw_only=True)
class BerichtErgebnis:
    """Ergebnis je Messdatei: entweder ``bericht`` (Pfad) oder ``fehler`` (Text)."""

    messdatei: Path
    bericht: Path | None = None
    fehler: str | None = None


# --- Zellen ----------------------------------------------------------------------------------

_KOPF = """\
# Messbericht

Automatisch erzeugt am {zeit} mit ldv_automation {software}.

Die Ausgaben sind eingebettet. Zum erneuten Ausführen (in Jupyter: *Restart & Run All*) muss das
Paket `ldv_automation` installiert sein. Liegt die Messdatei nicht mehr am gespeicherten Ort, wird
sie neben diesem Notebook gesucht und an der Prüfsumme erkannt."""

_IMPORTE = """\
from ldv_automation.auswertung import werte_aus
from ldv_automation.bericht import inhalt
from ldv_automation.darstellung.auswahl import PaarCache

MESSDATEI = {messdatei}
SHA256 = {sha256}
ERZEUGT_MIT = {software}
ANTRIEBSPUNKT = {antriebspunkt}  # None: Ref2/Ref1, falls vorhanden
BAENDER_HZ = ()  # Beispiel: ((10.0, 200.0),); leer: ganzer Frequenzbereich
FORMEN_MAX = {formen_max}  # höchste Spitzen, an denen eine Schwingform gezeigt wird"""

_AUSWERTUNG = """\
auswertung = werte_aus(
    daten,
    annahmen=geladen.annahmen,
    antriebspunkt=ANTRIEBSPUNKT or inhalt.antriebspunkt_aus(daten.cp),
    baender=BAENDER_HZ or inhalt.gesamtband(daten.frequenz_hz),
)
cache = PaarCache(daten, annahmen=auswertung.annahmen)
paar = inhalt.standard_paar(daten)
inhalt.annahmen(auswertung)"""


def _abschnitt(titel: str, *quellen: str) -> list[Zelle]:
    return [
        Zelle("markdown", f"## {titel}", titel),
        *(Zelle("code", quelle, titel) for quelle in quellen),
    ]


def _zellen_vor_formen(a: BerichtAngaben) -> list[Zelle]:
    kopf = _KOPF.format(zeit=f"{a.erstellt:%d.%m.%Y %H:%M}", software=a.software)
    importe = _IMPORTE.format(
        messdatei=repr(a.messdatei),
        sha256=repr(a.sha256),
        software=repr(a.software),
        antriebspunkt=repr(a.antriebspunkt),
        formen_max=repr(a.formen_max),
    )
    return [
        Zelle("markdown", kopf, "Kopf"),
        Zelle("code", importe, "Einstellungen des Berichts"),
        *_abschnitt(
            "Messdatei und Einstellungen",
            "geladen = inhalt.lade_messung(MESSDATEI, SHA256)\n"
            "daten = geladen.messdaten\n"
            "inhalt.herkunft(geladen, ERZEUGT_MIT)",
        ),
        *_abschnitt("Auswertung und Annahmen", _AUSWERTUNG),
        *_abschnitt(
            "Spektrum",
            "spektrum = inhalt.spektrum(auswertung, cache)\nspektrum.text",
            "spektrum.bild",
        ),
        *_abschnitt(
            "Übertragungsfunktion und Kohärenz",
            "frf = inhalt.frf(cache, paar)\nfrf.text",
            "frf.bild",
        ),
        *_abschnitt(
            "Kennwerte",
            "spitzen = inhalt.spitzenkurve(cache, paar)\nspitzen.text",
            "spitzen.bild",
            "inhalt.kennwerte(auswertung, paar)",
        ),
        *_abschnitt(
            "Schwingformen",
            "formen = inhalt.spitzen_auswahl(auswertung, paar, FORMEN_MAX)\n"
            "inhalt.formen_uebersicht(auswertung, paar, formen)",
        ),
    ]


def _zellen_formen(anzahl: int) -> list[Zelle]:
    zellen: list[Zelle] = []
    for nr in range(1, anzahl + 1):
        titel = f"Schwingform {nr}"
        aufruf = f"form = inhalt.schwingform(auswertung, cache, paar, formen, {nr})\nform.text"
        zellen += [Zelle("code", aufruf, titel), Zelle("code", "form.bild", titel)]
    return zellen


def _zellen_schluss() -> list[Zelle]:
    return [
        *_abschnitt(
            "Qualitätsmaße",
            "masse = inhalt.qualitaetsmasse(auswertung, paar, formen)\ninhalt.antriebspunkt(masse)",
            "kohaerenz = inhalt.kohaerenz(masse)\nkohaerenz.text",
            "kohaerenz.bild",
            "auto_mac = inhalt.auto_mac(masse)\nauto_mac.text",
            "auto_mac.bild",
            "inhalt.formentabelle(masse)",
        ),
        *_abschnitt("Prüfungen", "inhalt.pruefungen(auswertung)"),
    ]


def baue_zellen(angaben: BerichtAngaben, formen: int = 0) -> list[Zelle]:
    """Alle Zellen des Berichts mit ``formen`` Schwingformen."""
    return [*_zellen_vor_formen(angaben), *_zellen_formen(formen), *_zellen_schluss()]


# --- Ausführen -------------------------------------------------------------------------------


def _ausgabe(wert: object) -> dict[str, str]:
    """Darstellungen eines Werts wie in Jupyter (Text immer, dazu Markdown bzw. PNG)."""
    daten = {"text/plain": repr(wert)}
    if (markdown := getattr(wert, "_repr_markdown_", None)) is not None:
        daten["text/markdown"] = markdown()
    if (png := getattr(wert, "_repr_png_", None)) is not None:
        daten["image/png"] = base64.b64encode(png()).decode("ascii")
    return daten


def _fuehre_zelle_aus(quelle: str, raum: dict[str, Any]) -> dict[str, str] | None:
    """Führt eine Code-Zelle aus; Rückgabe ist die Darstellung des letzten Ausdrucks.

    Der Code stammt aus den Vorlagen dieses Moduls, Fremddaten darin sind Literale.
    """
    baum = ast.parse(quelle)
    letzter = baum.body[-1]
    if not isinstance(letzter, ast.Expr):
        exec(compile(baum, "<bericht>", "exec"), raum)
        return None
    baum.body.pop()
    exec(compile(baum, "<bericht>", "exec"), raum)
    wert = eval(compile(ast.Expression(letzter.value), "<bericht>", "eval"), raum)
    return _ausgabe(wert)


def _als_json(zellen: Iterable[Zelle], raum: dict[str, Any], bisher: list[dict[str, Any]]) -> None:
    """Führt ``zellen`` aus und hängt sie mit ihren Ausgaben als nbformat-Zellen an ``bisher``."""
    nummer = sum(z["cell_type"] == "code" for z in bisher)
    for zelle in zellen:
        eintrag: dict[str, Any] = {
            "cell_type": zelle.art,
            "id": f"zelle-{len(bisher) + 1:02d}",
            "metadata": {},
            "source": zelle.quelle,
        }
        if zelle.art == "code":
            nummer += 1
            try:
                daten = _fuehre_zelle_aus(zelle.quelle, raum)
            except Exception as exc:  # jede Ursache mit dem Abschnitt weiterreichen
                raise BerichtFehler(f"{zelle.titel}: {type(exc).__name__}: {exc}") from exc
            eintrag["execution_count"] = nummer
            eintrag["outputs"] = (
                []
                if daten is None
                else [
                    {
                        "output_type": "execute_result",
                        "execution_count": nummer,
                        "metadata": {},
                        "data": daten,
                    }
                ]
            )
        bisher.append(eintrag)


# --- Schreiben -------------------------------------------------------------------------------


def schreibe_notebook(notebook: dict[str, Any], ziel: Path) -> None:
    """Schreibt vollständig oder gar nicht; eine vorhandene Datei bleibt unberührt.

    Raises
    ------
    FileExistsError
        ``ziel`` existiert bereits.
    """
    inhalt = (json.dumps(notebook, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    temp = ziel.with_name(f".{ziel.name}.{os.getpid()}.tmp")
    try:
        temp.write_bytes(inhalt)
        _pruefe_frei(ziel)  # os.rename ersetzt unter POSIX still, unter Windows nicht
        os.rename(temp, ziel)
    finally:
        temp.unlink(missing_ok=True)


def _pruefe_frei(ziel: Path) -> None:
    if os.path.lexists(ziel):
        raise FileExistsError(f"Bericht existiert bereits und wird nicht überschrieben: {ziel}")


def _standardziele(messdatei: Path) -> Iterable[Path]:
    basis = f"{messdatei.stem}_bericht"
    yield messdatei.with_name(basis + ENDUNG)
    nr = 2
    while True:
        yield messdatei.with_name(f"{basis}_{nr}{ENDUNG}")
        nr += 1


def _schreibe_neben(notebook: dict[str, Any], messdatei: Path) -> Path:
    """Schreibt unter dem ersten freien Standardnamen neben die Messdatei."""
    for ziel in _standardziele(messdatei):
        if os.path.lexists(ziel):
            continue
        try:
            schreibe_notebook(notebook, ziel)
        except FileExistsError:  # inzwischen von anderer Seite angelegt
            continue
        return ziel
    raise AssertionError("unerreichbar")  # pragma: no cover


def _sha256_oder_fehler(messdatei: Path, erwartet: str | None) -> str:
    if not messdatei.is_file():
        raise LadeFehler(f"Messdatei nicht gefunden: {messdatei}")
    summe = sha256_datei(messdatei)
    if erwartet is not None and summe != erwartet:
        raise LadeFehler(f"Messdatei verändert (andere Prüfsumme SHA-256): {messdatei}")
    return summe


def erzeuge_bericht(
    messdatei: str | Path,
    ziel: str | Path | None = None,
    *,
    sha256_erwartet: str | None = None,
    antriebspunkt: Antriebspunkt | None = None,
    formen_max: int = FORMEN_MAX,
    build_info: BuildInfo | None = None,
    jetzt: Callable[[], datetime] | None = None,
) -> Path:
    """Erzeugt den Jupyter-Bericht einer Messdatei; die Messdatei wird nur gelesen.

    Parameters
    ----------
    messdatei : str or Path
        Messdatei (``.svd``).
    ziel : str or Path, optional
        Zieldatei ``.ipynb``. Ohne Angabe ``<Name>_bericht.ipynb`` neben der Messdatei, bei
        vorhandener Datei ``_2``, ``_3`` ….
    sha256_erwartet : str, optional
        Prüfsumme, die die Messdatei haben muss (z. B. die der angezeigten Datei).
    antriebspunkt : tuple, optional
        Treibpunkt ``(Antwort, Referenz, Art)`` für P-08; ohne Angabe automatisch.
    formen_max : int, optional
        Höchstzahl der Schwingformen (höchste Spitzen).
    build_info, jetzt : optional
        Versionsangabe und Uhr (für Tests).

    Returns
    -------
    Path
        Geschriebenes Notebook.

    Raises
    ------
    LadeFehler
        Messdatei fehlt oder wurde vor bzw. während des Laufs verändert.
    BerichtFehler
        Ein Abschnitt ließ sich nicht berechnen (z. B. Datei nicht lesbar).
    FileExistsError, FileNotFoundError, ValueError
        Ziel vorhanden, Zielordner fehlt, Endung oder ``formen_max`` ungültig.
    """
    if isinstance(formen_max, bool) or not isinstance(formen_max, int) or formen_max < 0:
        raise ValueError(f"Zahl der Schwingformen muss ganz und mindestens 0 sein: {formen_max!r}")
    quelle = Path(os.path.abspath(messdatei))
    zieldatei = None if ziel is None else Path(ziel)
    if zieldatei is not None:
        if zieldatei.suffix.lower() != ENDUNG:
            raise ValueError(f"Der Bericht braucht die Endung {ENDUNG}: {zieldatei}")
        if not zieldatei.parent.is_dir():
            raise FileNotFoundError(f"Zielordner fehlt: {zieldatei.parent}")
        _pruefe_frei(zieldatei)
    summe = _sha256_oder_fehler(quelle, sha256_erwartet)

    from .inhalt import software_text  # lädt matplotlib, deshalb erst hier

    info = build_info or ermittle_build_info()
    zeit = jetzt() if jetzt else datetime.now().astimezone()
    angaben = BerichtAngaben(
        messdatei=str(quelle),
        sha256=summe,
        software=software_text(info),
        erstellt=zeit,
        antriebspunkt=antriebspunkt,
        formen_max=formen_max,
    )
    raum: dict[str, Any] = {"__name__": "__bericht__"}
    zellen: list[dict[str, Any]] = []
    _als_json(_zellen_vor_formen(angaben), raum, zellen)
    _als_json([*_zellen_formen(len(raum["formen"])), *_zellen_schluss()], raum, zellen)
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
            "ldv_automation": {
                "format": FORMAT,
                "format_version": FORMAT_VERSION,
                "messdatei": quelle.name,
                "messdatei_sha256": summe,
                "erstellt": zeit.isoformat(timespec="seconds"),
                "software": {
                    "paket_version": info.paket_version,
                    "git_hash": info.git_hash,
                    "git_dirty": info.git_dirty,
                },
            },
        },
        "cells": zellen,
    }
    _sha256_oder_fehler(quelle, summe)  # während des Laufs verändert?
    if zieldatei is None:
        return _schreibe_neben(notebook, quelle)
    schreibe_notebook(notebook, zieldatei)
    return zieldatei


def _natuerlich(pfad: Path) -> list[tuple[int, int, str]]:
    """Sortierschlüssel mit Zahlen als Zahlen (``_2`` vor ``_10``)."""
    teile = re.split(r"([0-9]+)", pfad.name)
    return [(0, int(t), "") if i % 2 else (1, 0, t.casefold()) for i, t in enumerate(teile)]


def messdateien(ordner: Path) -> list[Path]:
    """Messdateien ``.svd`` direkt im Ordner, natürlich sortiert (versteckte ausgenommen)."""
    return sorted(
        (
            p
            for p in ordner.iterdir()
            if p.is_file() and p.suffix.lower() == ".svd" and not p.name.startswith(".")
        ),
        key=_natuerlich,
    )


def erzeuge_berichte(
    ordner: str | Path,
    *,
    formen_max: int = FORMEN_MAX,
    melde: Callable[[BerichtErgebnis], None] | None = None,
) -> tuple[BerichtErgebnis, ...]:
    """Je Messdatei ``.svd`` des Ordners einen Bericht; ein Fehler hält die anderen nicht auf.

    Parameters
    ----------
    ordner : str or Path
        Ordner mit den Messdateien (ohne Unterordner), z. B. der Ordner eines Messlaufs.
    formen_max : int, optional
        Höchstzahl der Schwingformen je Bericht.
    melde : callable, optional
        Wird nach jeder Datei mit ihrem Ergebnis aufgerufen (Fortschritt).

    Raises
    ------
    NotADirectoryError
        ``ordner`` ist kein Ordner.
    """
    basis = Path(ordner)
    if not basis.is_dir():
        raise NotADirectoryError(f"Kein Ordner: {basis}")
    ergebnisse: list[BerichtErgebnis] = []
    dateien: Sequence[Path] = messdateien(basis)
    for datei in dateien:
        try:
            ergebnis = BerichtErgebnis(
                messdatei=datei, bericht=erzeuge_bericht(datei, formen_max=formen_max)
            )
        except (BerichtFehler, LadeFehler, OSError, ValueError) as exc:
            ergebnis = BerichtErgebnis(messdatei=datei, fehler=str(exc))
        ergebnisse.append(ergebnis)
        if melde is not None:
            melde(ergebnis)
    return tuple(ergebnisse)
