"""Messrechner-Skript (R-080): Warteschlange, Parameter, Trockenlauf - ohne zu messen.

Gehoert zu ``pruefanleitung_skript.md`` und ``gesamttest_0.4.0.md``. Es entsteht auf Basis von
``software/tools/beispiele/skript_trockenlauf.py`` und steuert dieselbe Ablaufsteuerung wie die
Oberflaeche (Paket ``ldv_automation``, Version 0.4.0).

**Dieses Skript misst nie.** Echtes Messen aus einem Skript braucht eine ausdrueckliche Freigabe
(R-081); dieses Skript erteilt sie nie. Der Modus ``messen-sperre`` prueft, dass ``starte_messung``
ohne Freigabe verweigert wird. Echte Messungen macht ``skript_messen_pruefung.py``.

Modi (``--modus``)
------------------
``simulator`` (Standard)
    Alles gegen den Simulator, ohne PSV und ohne Vibrometer. Keine Betriebssperre.
``nur-lesen``
    Verbindet mit der echten PSV (Betriebsart NUR_LESEN), legt nichts an und startet nichts.
``trockenlauf``
    Legt die Warteschlange an und fuehrt einen Trockenlauf gegen die echte PSV aus. Der
    Trockenlauf laedt die ``.set`` in PSV und ersetzt dabei den in PSV geladenen Abgleich.
``messen-sperre``
    Verbindet mit der echten PSV und ruft ``starte_messung`` ohne ``freigabe`` auf. Erwartet
    wird ``MessenGesperrt`` (R-081); es wird nichts gestartet. Sollte doch ein Durchgang
    entstehen, bricht das Skript ihn sofort ab und endet mit Rueckgabewert 3.

Aufruf (PowerShell, ``$PY`` ist die Python-Datei der venv, siehe Pruefanleitung)::

    & $PY "$S\\tools\\skript_messrechner_trockenlauf.py"
    & $PY "$S\\tools\\skript_messrechner_trockenlauf.py" --modus nur-lesen --halten
    & $PY "$S\\tools\\skript_messrechner_trockenlauf.py" --modus trockenlauf

Rueckgabewerte: 0 in Ordnung (bzw. Erwartung erfuellt), 1 Fehler, 2 Geraet belegt (Sperre),
3 ``messen-sperre`` haette gestartet, 130 Abbruch mit Strg+C.

Die Pfade stehen als Konstanten direkt unter diesem Text; ``--messdaten`` und ``--set``
ueberschreiben sie. Messdaten gehoeren nie unter ``PyCharmProject``.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import (
    Anlass,
    Durchgang,
    DurchgangBericht,
    EntscheidungNoetig,
    FehlerPolitik,
    GeraetBelegt,
    MessenGesperrt,
    PausenPolitik,
    Politik,
    SkriptFehler,
    SkriptSitzung,
    oeffne,
)

# --- Pfade des Messrechners (hier anpassen, falls die Ordner anders heissen) -------------------

ARBEITSORDNER = Path(r"D:\Messdaten\DAL\BA Jakob Busch")
"""Arbeitsordner auf dem Messrechner (nicht unter ``PyCharmProject``)."""

MESSDATEN_ORDNER = ARBEITSORDNER / "gesamttest_0.4.0" / "daten_skript"
"""Ablage der Durchgangsordner dieses Skripts (Protokolle, Ereignisse); die Oberflaeche nutzt
``gesamttest_0.4.0\\daten``, damit sich beide nicht mischen."""

SET_DATEI = ARBEITSORDNER / "gesamttest_0.4.0" / "vorlagen" / "test_5000Hz.set"
"""Test-Einstellungsdatei vom 2026-11-23 (FFT 0 bis 5 kHz, 400 Linien, Mittelung komplex 3)."""

BANDBREITE_HZ = 6250.0
"""Voreingestellte Bandbreite in Hz. Muss eine von PSV gemeldete Stufe sein (ADR-031); am
2026-11-23 hat PSV 6250 Hz angenommen. Ob sie auch in der Stufenliste steht, zeigt die
Oberflaeche (Pruefanleitung, Schritt 0)."""

MITTELUNGEN = 5
"""Voreingestellte Mittelungsanzahl der ersten Messung (am 2026-11-23 mit 6250 Hz getestet)."""

TIMEOUT_S = 300.0
"""Hoechstdauer des Trockenlaufs in s (danach ``SkriptTimeout``; der Durchgang laeuft weiter und
wird beim Beenden des Skripts abgebrochen)."""

MODI = ("simulator", "nur-lesen", "trockenlauf", "messen-sperre")
"""Zulaessige Werte von ``--modus``."""

ABBRUCH_VERSUCHE = 100
"""Abfragen (je ``ABBRUCH_PAUSE_S``), um einen unerwartet gestarteten Durchgang abzubrechen
(``messen-sperre``) bzw. auf die Uebernahme einer Bestaetigung zu warten."""

ABBRUCH_PAUSE_S = 0.05
"""Pause zwischen zwei Abbruchversuchen in s."""

BESTAETIGUNG = "JA"
"""Text, der vor einer Verbindung mit der echten PSV eingetippt werden muss."""

_POLITIK_FEHLER = {
    "anhalten": FehlerPolitik.ANHALTEN,
    "ueberspringen": FehlerPolitik.UEBERSPRINGEN,
    "abbrechen": FehlerPolitik.ABBRECHEN,
}
_POLITIK_PAUSE = {"bestaetigen": PausenPolitik.BESTAETIGEN, "anhalten": PausenPolitik.ANHALTEN}
PAUSE_FRAGEN = "fragen"
"""``--pausenpunkt fragen``: Das Skript haelt am Pausenpunkt an und wartet auf ENTER (Strg+C bricht
den Durchgang ab); die Person uebernimmt die Verantwortung, nicht das Skript."""


def _ereignis_ausgeben(e: object) -> None:
    """Gibt Fehler und Zustandsmeldungen der Sitzung aus (alles andere bleibt im Protokoll)."""
    art = getattr(e, "art", "")
    if art in ("fehler", "pausenpunkt", "abgleich_warnung", "abgleich_hinweis"):
        print(f"  [{art}] {getattr(e, 'text', '')}")


def baue_warteschlange(
    s: SkriptSitzung,
    einstellungsdatei: Path,
    *,
    bandbreite_hz: float,
    mittelungen: int,
    fehlerprobe: str | None,
) -> None:
    """Legt zwei Messungen und einen Pausenpunkt an (optional mit einer Fehlerprobe).

    Parameters
    ----------
    s : SkriptSitzung
        Offene Sitzung.
    einstellungsdatei : pathlib.Path
        ``.set`` der Messungen.
    bandbreite_hz : float
        Bandbreite der ersten Messung in Hz (PSV-Stufe).
    mittelungen : int
        Mittelungsanzahl der ersten Messung.
    fehlerprobe : str or None
        ``None``; ``"parameter"``: ein ungueltiger Parameterwert wird im Skript abgewiesen
        (``ValueError``); ``"einstellungsdatei"``: eine dritte Messung verweist auf eine
        nicht vorhandene ``.set`` und fuehrt zu einem Messfehler (ohne Wirkung am Geraet).
    """
    mitte = s.messung(
        "Skript_Mitte", einstellungsdatei, parameter={"mittelung.anzahl": mittelungen}
    )
    s.pausenpunkt("Skript-Pausenpunkt: Sensorkopf umsetzen (hier nur Test)")
    s.messung("Skript_Rand", einstellungsdatei)
    s.setze_parameter(mitte, fft__bandbreite_hz=bandbreite_hz)  # Wert einer Messung aendern
    if fehlerprobe == "einstellungsdatei":
        fehlt = einstellungsdatei.with_name("diese_datei_gibt_es_nicht.set")
        s.messung("Skript_Fehlerprobe", fehlt, notiz="Fehlerprobe: .set fehlt absichtlich")
    print("Warteschlange:")
    for e in s.eintraege():
        print(f"  {e.art:12} {e.name or e.text:22} {dict(e.parameter) or ''}")
    if fehlerprobe == "parameter":
        try:
            s.setze_parameter(mitte, fft__linien=0)
        except ValueError as fehler:
            print(f"Fehlerprobe Parameter: erwartet abgewiesen -> {fehler}")
        else:  # pragma: no cover - der Katalog verlangt linien >= 1
            raise SkriptFehler("Fehlerprobe Parameter: fft.linien=0 wurde NICHT abgewiesen")


def _bericht_ausgeben(bericht: DurchgangBericht) -> None:
    """Gibt Ergebnis, Ordner und je Messprotokoll Status, Quelle und Parameter aus."""
    print(f"Ergebnis: {bericht.ergebnis.value if bericht.ergebnis else 'offen'}")
    print(f"Zusammenfassung: {dict(bericht.zusammenfassung)}")
    print(f"Vollstaendig: {'ja' if bericht.vollstaendig else 'NEIN (siehe Zusammenfassung)'}")
    print(f"Ordner: {bericht.ordner}")
    for protokoll in bericht.lese_messprotokolle():
        geaendert = {
            z["schluessel"]: z["soll"]
            for z in protokoll["geaenderte_parameter"]  # type: ignore[attr-defined]
        }
        print(
            f"  {protokoll['name']}: Status {protokoll['status']}, Quelle {protokoll['quelle']}, "
            f"geaenderte Parameter {geaendert}"
        )


def _frage_pausenpunkt(
    durchgang: Durchgang, eingabe: Callable[[str], str]
) -> Callable[[Anlass], None]:
    """Rueckruf fuer ``--pausenpunkt fragen``: ENTER bestaetigt, Strg+C bricht den Durchgang ab."""

    def rueckruf(anlass: Anlass) -> None:
        eingabe(f"Pausenpunkt '{anlass.name}'. ENTER zum Bestaetigen (Strg+C bricht ab): ")
        durchgang.bestaetige()
        for _ in range(
            ABBRUCH_VERSUCHE
        ):  # warten, bis die Steuerung die Bestaetigung uebernommen hat
            if durchgang.offener_pausenpunkt is None:
                break
            time.sleep(ABBRUCH_PAUSE_S)

    return rueckruf


def lauf(
    modus: str,
    messdaten: Path,
    einstellungsdatei: Path,
    *,
    bandbreite_hz: float = BANDBREITE_HZ,
    mittelungen: int = MITTELUNGEN,
    politik: Politik | None = None,
    fehlerprobe: str | None = None,
    halten: bool = False,
    konfig: Path | None = None,
    pause_fragen: bool = False,
    eingabe: Callable[[str], str] = input,
) -> int:
    """Fuehrt den gewaehlten Modus aus (Rueckgabewerte siehe Modul-Docstring).

    Parameters
    ----------
    modus : str
        Einer der Werte aus :data:`MODI`.
    messdaten, einstellungsdatei : pathlib.Path
        Messdaten-Ordner und ``.set``.
    bandbreite_hz : float
        Bandbreite der ersten Messung in Hz.
    mittelungen : int
        Mittelungsanzahl der ersten Messung.
    politik : Politik, optional
        Fehler- und Pausenpolitik (Standard: Pausenpunkt selbst bestaetigen, bei Fehler anhalten).
    fehlerprobe : str, optional
        ``"parameter"`` oder ``"einstellungsdatei"`` (siehe :func:`baue_warteschlange`).
    halten : bool
        ``True``: nach dem Modus bleibt die Verbindung bis ENTER bestehen (Sperrprobe).
    konfig : pathlib.Path, optional
        Konfigurationsdatei des Messrechners (Prozessname, Fristen); ohne sie Standardwerte.
    pause_fragen : bool
        ``True``: An einem Pausenpunkt fragt das Skript per ENTER nach (Politik ``ANHALTEN``).
    eingabe : callable
        Ersatz fuer ``input`` (Tests).
    """
    psv = modus != "simulator"
    betriebsart = Betriebsart.NUR_LESEN if psv else Betriebsart.SIMULATOR
    politik = politik or Politik(pausenpunkt=PausenPolitik.BESTAETIGEN)
    print(f"Modus: {modus}  (PSV: {'ja' if psv else 'nein, Simulator'})")
    print(f"Prozess-ID: {os.getpid()}  Messdaten: {messdaten}  .set: {einstellungsdatei}")
    zusatz = {} if konfig is None else {"konfig": konfig}
    with oeffne(messdaten=messdaten, psv=psv, betriebsart=betriebsart, **zusatz) as s:
        print("Verbunden." + (" Sperre fuer die Oberflaeche gehalten." if psv else ""))
        rueckgabe = 0
        if modus in ("simulator", "trockenlauf", "messen-sperre"):
            baue_warteschlange(
                s,
                einstellungsdatei,
                bandbreite_hz=bandbreite_hz,
                mittelungen=mittelungen,
                fehlerprobe=fehlerprobe,
            )
        if modus in ("simulator", "trockenlauf"):
            durchgang = s.starte_trockenlauf(politik=politik)
            bericht = durchgang.warte(
                bei_ereignis=_ereignis_ausgeben,
                bei_pausenpunkt=_frage_pausenpunkt(durchgang, eingabe) if pause_fragen else None,
                timeout_s=TIMEOUT_S,
            )
            _bericht_ausgeben(bericht)
            rueckgabe = 0 if bericht.vollstaendig else 1
        elif modus == "messen-sperre":
            rueckgabe = _pruefe_messsperre(s)
        else:
            print("NUR_LESEN: nichts angelegt, nichts gestartet.")
        if halten:
            eingabe("Verbindung bleibt bestehen. ENTER zum Trennen (Strg+C bricht ebenfalls ab): ")
    return rueckgabe


def _pruefe_messsperre(s: SkriptSitzung) -> int:
    """Ruft ``starte_messung`` auf und erwartet ``MessenGesperrt``; sonst sofort abbrechen."""
    try:
        durchgang = s.starte_messung("Skript_Sperrprobe")
    except MessenGesperrt as fehler:
        print(f"OK, erwartet: MessenGesperrt -> {fehler}")
        return 0
    for _ in range(ABBRUCH_VERSUCHE):  # darf nie passieren: sofort abbrechen
        try:
            durchgang.brich_ab()
            break
        except ValueError:  # Durchgang noch im Zustand "bereit": kurz warten und erneut versuchen
            time.sleep(ABBRUCH_PAUSE_S)
    print(
        "ACHTUNG: starte_messung wurde NICHT gesperrt, der Durchgang wurde abgebrochen. "
        "PSV pruefen, Generator aus, Befund notieren.",
        file=sys.stderr,
    )
    return 3


def main(argv: Sequence[str] | None = None, eingabe: Callable[[str], str] = input) -> int:
    """Einstieg; siehe Modul-Docstring fuer Modi und Rueckgabewerte."""
    parser = argparse.ArgumentParser(description="Messrechner-Skript: Trockenlauf ohne Messen")
    parser.add_argument("--modus", choices=MODI, default="simulator")
    parser.add_argument("--messdaten", type=Path, default=MESSDATEN_ORDNER)
    parser.add_argument("--set", type=Path, default=SET_DATEI, dest="set_datei")
    parser.add_argument("--konfig", type=Path, help="Konfigurationsdatei des Messrechners")
    parser.add_argument("--bandbreite-hz", type=float, default=BANDBREITE_HZ)
    parser.add_argument("--mittelungen", type=int, default=MITTELUNGEN)
    parser.add_argument(
        "--pausenpunkt", choices=[*sorted(_POLITIK_PAUSE), PAUSE_FRAGEN], default="bestaetigen"
    )
    parser.add_argument("--fehler", choices=sorted(_POLITIK_FEHLER), default="anhalten")
    parser.add_argument("--fehlerprobe", choices=("parameter", "einstellungsdatei"))
    parser.add_argument("--halten", action="store_true", help="bis ENTER verbunden bleiben")
    args = parser.parse_args(argv)
    if not args.set_datei.is_file():  # vor allem anderen: nichts anlegen, nichts verbinden
        print(f"Abbruch: Einstellungsdatei nicht gefunden: {args.set_datei}", file=sys.stderr)
        return 1
    if args.modus != "simulator":
        print(
            "Verbindung mit der ECHTEN PSV. Generator aus, Shaker getrennt, kein PSV-Dialog offen."
        )
        if eingabe(f"Zum Fortfahren {BESTAETIGUNG} eintippen: ").strip() != BESTAETIGUNG:
            print("Abbruch: nicht bestaetigt, nichts verbunden.", file=sys.stderr)
            return 1
    pause_fragen = args.pausenpunkt == PAUSE_FRAGEN
    politik = Politik(
        fehler=_POLITIK_FEHLER[args.fehler],
        pausenpunkt=PausenPolitik.ANHALTEN if pause_fragen else _POLITIK_PAUSE[args.pausenpunkt],
    )
    args.messdaten.mkdir(parents=True, exist_ok=True)
    try:
        return lauf(
            args.modus,
            args.messdaten.resolve(),
            args.set_datei.resolve(),
            bandbreite_hz=args.bandbreite_hz,
            mittelungen=args.mittelungen,
            politik=politik,
            fehlerprobe=args.fehlerprobe,
            halten=args.halten,
            konfig=args.konfig,
            pause_fragen=pause_fragen,
            eingabe=eingabe,
        )
    except KeyboardInterrupt:
        print("Abbruch mit Strg+C: Durchgang abgebrochen und getrennt (Warnungen oben beachten).")
        return 130
    except GeraetBelegt as fehler:  # Oberflaeche oder anderes Skript haelt die PSV
        print(f"Abbruch: {fehler}", file=sys.stderr)
        return 2
    except EntscheidungNoetig as fehler:
        anlass: Anlass = fehler.info
        print(
            f"Angehalten: {anlass.art} '{anlass.name}': {anlass.text}\n"
            "Das Skript entscheidet nicht selbst (Politik ANHALTEN); der Durchgang wird "
            "beim Beenden abgebrochen.",
            file=sys.stderr,
        )
        return 1
    except SkriptFehler as fehler:
        print(f"Abbruch: {type(fehler).__name__}: {fehler}", file=sys.stderr)
        return 1
    except (
        ValueError
    ) as fehler:  # Start abgelehnt (z. B. Bandbreite keine PSV-Stufe), ungueltige Eingabe
        print(f"Abbruch, Start abgelehnt: {fehler}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
