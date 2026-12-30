r"""Liest die Messeinstellungen von PSV am Messrechner, rein lesend (Paket M0 von PL-090).

Zweck: klärt die offenen Punkte V1, V2 (nur Lesen), V4 (Filter-ProgID, nur Registry lesen) und
V5/Fensterparameter aus ``in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md``:

* Welche Einstellungs-Properties sind im Datenerfassungsmodus lesbar, mit welchen Werten
  (Enum-Zahlen) oder Fehlertexten? (Kanäle, Trigger, SE, Frequenz, Allgemein, Generator,
  Front End, Fenster einschließlich ``WindowFunctionParams``, Inv.-Zusammenhang über
  ``Unit``/``Calibration``.)
* Vibrometerweg: ``VibrometersProperties.Item(i).VibControllerSettings`` gegen
  ``Infos.Vibrometers(1).Controllers(0).Settings``, beide nur gelesen und nebeneinander
  protokolliert. ``Save()``/``Load()`` werden nicht aufgerufen.
* ProgIDs der Filterobjekte (``PolyDigitalFilters.*``) und Signalformen (``PolyWaveforms.*``)
  aus der Registry. Es wird kein Objekt erzeugt.

Sicherheit (dokumentierte Ausnahme der Lesewerkzeuge, kein Whitelist-Proxy von
``erkundung.py``): Jeder COM-Zugriff läuft über :class:`Lesend`. Die Klasse reicht nur
Namen aus :data:`ERLAUBT` als Lesezugriff weiter, ``Item(i)`` nur mit ganzer Zahl,
``GetApplication`` nur mit ``False`` (kein Start von PSV), und verweigert jede Zuweisung und
jedes Löschen. Ein statischer Test prüft zusätzlich, dass der Quelltext keine Zuweisung an
Attribute und keine Schreib-, Start- oder Messmethoden enthält. Generator, Laser, Messung
und Scan werden nicht angefasst; Lesen von ``GeneratorsOn`` ändert nichts.

Voraussetzung: PSV läuft im Datenerfassungsmodus, keine Messung, keine offenen
Einstellungsdialoge, Generator aus. Läuft kein PSV-Prozess, wird ``PSV.AcquisitionInstance``
nicht angelegt (COM könnte PSV sonst selbst starten).

Aufruf (Windows, Python 3.11, pywin32)::

    python psv_einstellungen_erkunden.py --out D:\Messdaten\erkundung

Annahmen: Namen und Verschachtelung der Vibrometer-Objekte stammen aus dem Handbuch und sind am
Gerät unbestätigt; ein nicht vorhandener Name ergibt einen Fehlereintrag, keinen Abbruch.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import socket
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SKRIPT_VERSION = "0.1.0"
SCHEMA_VERSION = 1
MAX_KANAELE = 32
MAX_ELEMENTE = 20
MAX_TIEFE = 3
VERBOTENER_ORDNER = "pycharmproject"
PROGID_PRAEFIXE = ("PolyDigitalFilters", "PolyWaveforms")

# --- Lesetabellen (Namen aus O15 Abschnitt 2, am Gerät unbestätigt) ------------------------
APP_PROPS = ("Version", "Mode")
ACQ_PROPS = ("State", "Mode", "GeneratorsOn")
ALLGEMEIN = (
    "SaveTimeDataForScan",
    "RealSampleFrequency",
    "AutoRemeasure",
    "AutoRemeasureAutoRange",
    "BandWidthExtension",
    "IsAutoRemeasurePossible",
    "PrincipalComponentAnalysis",
)
FFT = (
    "Bandwidth",
    "StartFrequency",
    "EndFrequency",
    "Lines",
    "SampleFrequency",
    "SampleResolution",
    "SampleTime",
    "Samples",
    "Overlap",
)
MITTELUNG = ("Type", "Count")
TRIGGER = (
    "Source",
    "Edge",
    "Level",
    "PreTrigger",
    "PreTriggerMin",
    "PreTriggerMax",
    "PreTriggerPossible",
    "AnalogSourceChannel",
    "PhaseFromRef",
)
SE = ("Mode", "SpeckleTracking")
FRONTEND = ("GeneratorAmplifierEnabled", "GeneratorAmplifierFactor")
KANAL = (
    "Name",
    "ShortName",
    "Type",
    "Active",
    "Reference",
    "ReferencePointIndex",
    "DirectionOfVibration",
    "InputRange",
    "InputCoupling",
    "InputImpedance",
    "ICPInput",
    "DifferentialInput",
    "Quantity",
    "Unit",
    "IntDiffPhysicalQuantity",
    "Calibration",
    "WindowFunction",
    "WindowFunctionParams",
    "WindowFunctionRMSCorrection",
    "SignalDelay",
    "SEActive",
    "VibrometerIndex",
)
FILTER_OBJEKT = ("Quality", "CutoffFreq", "CutoffFreq1", "CutoffFreq2", "Type", "Name")
GENERATOR = (
    "Active",
    "ActiveChannels",
    "MultipleChannels",
    "Amplitude",
    "Offset",
    "SteadyStateTime",
    "UseAmplitudeCorrection",
)
WELLENFORM = (
    "Type",
    "Name",
    "Frequency",
    "StartFrequency",
    "EndFrequency",
    "SweepTime",
    "BurstStart",
    "BurstLength",
    "BurstStartEx",
    "BurstLengthEx",
)
# Vibrometer: nur lesbare Baumknoten. Objekte werden bis MAX_TIEFE verfolgt, Sammlungen
# (Count/Item) bis MAX_ELEMENTE Einträge. Namen unbestätigt (O15 2.8).
VIB_BAUM = (
    "QuantitySettings",
    "FilterSettingsCollection",
    "BandwidthRange",
    "MaxVelocityRange",
    "Overrun",
    "DecoderClearMode",
    "Range",
    "Ranges",
    "FilterType",
    "Name",
    "Cutoff",
    "Passband",
    "Bandwidth",
    "Readout",
    "Overrange",
)
# (Has-Name, Abschnitts-Name, Titel, Properties)
SEKTIONEN: tuple[tuple[str, str, str, tuple[str, ...]], ...] = (
    ("HasGeneralProperties", "GeneralProperties", "Allgemein", ALLGEMEIN),
    ("HasFftProperties", "FftProperties", "Frequenz (FFT)", FFT),
    ("HasAverageProperties", "AverageProperties", "Mittelung", MITTELUNG),
    ("HasTriggerProperties", "TriggerProperties", "Trigger", TRIGGER),
    ("HasSignalEnhancementProperties", "SignalEnhancementProperties", "SE", SE),
    ("HasFrontEndProperties", "FrontEndProperties", "Front End", FRONTEND),
)

NAVIGATION = (
    "IsRunning",
    "Acquisition",
    "ActiveProperties",
    "Infos",
    "Vibrometers",
    "HasVibrometers",
    "HasVibrometersProperties",
    "VibrometersProperties",
    "VibControllerSettings",
    "Controllers",
    "Controller",
    "Settings",
    "ChannelsProperties",
    "HasChannelsProperties",
    "GeneratorsProperties",
    "HasGeneratorsProperties",
    "DigitalFilter",
    "Waveform",
    "Count",
)
ERLAUBT: frozenset[str] = frozenset(
    set(APP_PROPS)
    | set(ACQ_PROPS)
    | set(KANAL)
    | set(FILTER_OBJEKT)
    | set(GENERATOR)
    | set(WELLENFORM)
    | set(VIB_BAUM)
    | set(NAVIGATION)
    | {n for has, get, _t, props in SEKTIONEN for n in (has, get, *props)}
)
_PRIMITIVE = (type(None), bool, int, float, str)


class VerweigertError(PermissionError):
    """Ein Zugriff außerhalb der Lese-Freigabe wurde verhindert."""


class Lesend:
    """Reicht nur freigegebene Lesezugriffe an ein COM-Objekt weiter (Default deny)."""

    __slots__ = ("_obj", "_pfad")

    def __init__(self, obj: Any, pfad: str) -> None:
        object.__setattr__(self, "_obj", obj)
        object.__setattr__(self, "_pfad", pfad)

    def __repr__(self) -> str:
        return f"<Lesend {self._pfad}>"

    def __getattr__(self, name: str) -> Any:
        if name in ("Item", "GetApplication"):
            return self._methode(name)
        if name not in ERLAUBT:
            raise VerweigertError(f"verweigert (Default deny): {self._pfad}.{name}")
        return _umhuellen(getattr(self._obj, name), f"{self._pfad}.{name}")

    def _methode(self, name: str) -> Callable[..., Any]:
        def aufruf(*args: Any) -> Any:
            if name == "Item":
                if len(args) != 1 or not _ist_int(args[0]) or args[0] < 0:
                    raise VerweigertError(f"verweigert: {self._pfad}.Item nur mit Index >= 0")
            elif args != (False,) or args[0] is not False:
                raise VerweigertError("verweigert: GetApplication nur mit False (kein PSV-Start)")
            return _umhuellen(getattr(self._obj, name)(*args), f"{self._pfad}.{name}{args}")

        return aufruf

    def __setattr__(self, name: str, value: Any) -> None:
        raise VerweigertError(f"verweigert: Zuweisung an {self._pfad}.{name}")

    def __delattr__(self, name: str) -> None:
        raise VerweigertError(f"verweigert: Löschen von {self._pfad}.{name}")


def _ist_int(wert: Any) -> bool:
    return isinstance(wert, int) and not isinstance(wert, bool)


def _umhuellen(wert: Any, pfad: str) -> Any:
    if isinstance(wert, _PRIMITIVE):
        return wert
    if isinstance(wert, (tuple, list)):
        return [_einfach(w) for w in wert]
    return Lesend(wert, pfad)


def _einfach(wert: Any) -> Any:
    """Wandelt einen Wert in etwas JSON-Fähiges um (Objekte nur als Typmarke)."""
    if isinstance(wert, _PRIMITIVE):
        return wert
    if isinstance(wert, (tuple, list)):
        return [_einfach(w) for w in wert]
    return f"<{type(wert).__name__}>"


def _fehlertext(exc: BaseException) -> str:
    text = " ".join(str(exc).split())
    return f"{type(exc).__name__}: {text}"[:300]


class Bericht:
    """Sammelt Einträge (Wert oder Fehler je Pfad) und Abschnittsmeldungen."""

    def __init__(self) -> None:
        self.eintraege: list[dict[str, Any]] = []
        self.abschnitte: list[dict[str, str]] = []

    def wert(self, abschnitt: str, pfad: str, wert: Any) -> None:
        """Protokolliert einen gelesenen Wert."""
        self.eintraege.append({"abschnitt": abschnitt, "pfad": pfad, "wert": _einfach(wert)})

    def fehler(self, abschnitt: str, pfad: str, exc: BaseException) -> None:
        """Protokolliert den Fehler eines Lesezugriffs."""
        self.eintraege.append({"abschnitt": abschnitt, "pfad": pfad, "fehler": _fehlertext(exc)})

    def hinweis(self, abschnitt: str, text: str) -> None:
        """Protokolliert einen Hinweis zum Abschnitt."""
        self.abschnitte.append({"abschnitt": abschnitt, "hinweis": text})


def lies_props(b: Bericht, abschnitt: str, praefix: str, obj: Any, namen: Sequence[str]) -> None:
    """Liest ``namen`` von ``obj``; jede Property liefert Wert oder Fehlereintrag."""
    for name in namen:
        try:
            wert = getattr(obj, name)
        except VerweigertError:
            raise
        except Exception as exc:
            b.fehler(abschnitt, f"{praefix}.{name}", exc)
        else:
            b.wert(abschnitt, f"{praefix}.{name}", wert)


def lies_sektion(
    b: Bericht, props: Any, has: str, get: str, titel: str, namen: Sequence[str]
) -> None:
    """Liest einen Einstellungsabschnitt, wenn ``has`` wahr ist."""
    try:
        vorhanden = getattr(props, has)
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel, has, exc)
        return
    b.wert(titel, has, vorhanden)
    if vorhanden is not True:
        return
    try:
        sektion = getattr(props, get)
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel, get, exc)
        return
    lies_props(b, titel, get, sektion, namen)


def lies_liste(b: Bericht, abschnitt: str, pfad: str, liste: Any, basis: int) -> list[Any]:
    """Liefert die Elemente einer Sammlung (``Count``/``Item``), höchstens ``MAX_KANAELE``."""
    try:
        anzahl = liste.Count
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(abschnitt, f"{pfad}.Count", exc)
        return []
    b.wert(abschnitt, f"{pfad}.Count", anzahl)
    if not _ist_int(anzahl):
        return []
    elemente = []
    for i in range(basis, basis + min(anzahl, MAX_KANAELE)):
        try:
            elemente.append((i, liste.Item(i)))
        except VerweigertError:
            raise
        except Exception as exc:
            b.fehler(abschnitt, f"{pfad}.Item({i})", exc)
    return elemente


def lies_baum(b: Bericht, abschnitt: str, pfad: str, obj: Any, tiefe: int) -> None:
    """Liest Vibrometer-Objekte rekursiv: Properties aus ``VIB_BAUM``, Sammlungen elementweise."""
    for name in VIB_BAUM:
        try:
            wert = getattr(obj, name)
        except VerweigertError:
            raise
        except Exception as exc:
            b.fehler(abschnitt, f"{pfad}.{name}", exc)
            continue
        if not isinstance(wert, Lesend):
            b.wert(abschnitt, f"{pfad}.{name}", wert)
            continue
        b.wert(abschnitt, f"{pfad}.{name}", "<Objekt>")
        if tiefe > 0:
            _baumknoten(b, abschnitt, f"{pfad}.{name}", wert, tiefe - 1)


def _baumknoten(b: Bericht, abschnitt: str, pfad: str, obj: Any, tiefe: int) -> None:
    try:
        anzahl = obj.Count
    except VerweigertError:
        raise
    except Exception:
        lies_baum(b, abschnitt, pfad, obj, tiefe)
        return
    b.wert(abschnitt, f"{pfad}.Count", anzahl)
    if not _ist_int(anzahl):
        return
    # Sammlungen sind teils 0-, teils 1-basiert (O15 2.8): Index 0 bis Count probieren; der
    # Fehler an der jeweils unzulässigen Grenze steht als Eintrag im Bericht.
    for i in range(0, min(anzahl, MAX_ELEMENTE) + 1):
        try:
            element = obj.Item(i)
        except VerweigertError:
            raise
        except Exception as exc:
            b.fehler(abschnitt, f"{pfad}.Item({i})", exc)
            continue
        lies_baum(b, abschnitt, f"{pfad}[{i}]", element, tiefe)


def lies_kanaele(b: Bericht, props: Any) -> None:
    """Liest alle Kanäle: Eigenschaften, Filterobjekt und Fensterparameter."""
    titel = "Kanäle"
    try:
        hat = props.HasChannelsProperties
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel, "HasChannelsProperties", exc)
        return
    b.wert(titel, "HasChannelsProperties", hat)
    if hat is not True:
        return
    try:
        kanaele = props.ChannelsProperties
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel, "ChannelsProperties", exc)
        return
    for i, kanal in lies_liste(b, titel, "ChannelsProperties", kanaele, 1):
        lies_props(b, titel, f"Kanal {i}", kanal, KANAL)
        try:
            filt = kanal.DigitalFilter
        except VerweigertError:
            raise
        except Exception as exc:
            b.fehler(titel, f"Kanal {i}.DigitalFilter", exc)
            continue
        if isinstance(filt, Lesend):
            lies_props(b, titel, f"Kanal {i}.DigitalFilter", filt, FILTER_OBJEKT)
        else:
            b.wert(titel, f"Kanal {i}.DigitalFilter", filt)


def lies_generatoren(b: Bericht, props: Any) -> None:
    """Liest die Generator-Properties (nur Lesen, kein Start, keine Zuweisung)."""
    titel = "Generator"
    try:
        hat = props.HasGeneratorsProperties
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel, "HasGeneratorsProperties", exc)
        return
    b.wert(titel, "HasGeneratorsProperties", hat)
    if hat is not True:
        return
    try:
        gens = props.GeneratorsProperties
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel, "GeneratorsProperties", exc)
        return
    for i, gen in lies_liste(b, titel, "GeneratorsProperties", gens, 1):
        lies_props(b, titel, f"Generator {i}", gen, GENERATOR)
        try:
            wf = gen.Waveform
        except VerweigertError:
            raise
        except Exception as exc:
            b.fehler(titel, f"Generator {i}.Waveform", exc)
            continue
        if isinstance(wf, Lesend):
            lies_props(b, titel, f"Generator {i}.Waveform", wf, WELLENFORM)


def lies_vibrometer(b: Bericht, acq: Any, props: Any) -> None:
    """Liest beide Vibrometerwege nebeneinander (Weg A: Properties, Weg B: Controller)."""
    titel_a = "Vibrometer Weg A (VibControllerSettings)"
    try:
        hat = props.HasVibrometersProperties
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel_a, "HasVibrometersProperties", exc)
    else:
        b.wert(titel_a, "HasVibrometersProperties", hat)
        if hat is True:
            try:
                vp = props.VibrometersProperties
            except VerweigertError:
                raise
            except Exception as exc:
                b.fehler(titel_a, "VibrometersProperties", exc)
            else:
                for i, eintrag in lies_liste(b, titel_a, "VibrometersProperties", vp, 1):
                    try:
                        settings = eintrag.VibControllerSettings
                    except VerweigertError:
                        raise
                    except Exception as exc:
                        b.fehler(
                            titel_a, f"VibrometersProperties.Item({i}).VibControllerSettings", exc
                        )
                        continue
                    pfad = f"VibrometersProperties.Item({i}).VibControllerSettings"
                    if isinstance(settings, Lesend):
                        lies_baum(b, titel_a, pfad, settings, MAX_TIEFE)
    titel_b = "Vibrometer Weg B (Controller.Settings)"
    try:
        infos = acq.Infos
        hat_v = infos.HasVibrometers
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel_b, "Infos.HasVibrometers", exc)
        return
    b.wert(titel_b, "Infos.HasVibrometers", hat_v)
    if hat_v is not True:
        return
    try:
        gruppe = infos.Vibrometers.Item(1)
        controller = gruppe.Controllers.Item(0)
        settings_b = controller.Settings
    except VerweigertError:
        raise
    except Exception as exc:
        b.fehler(titel_b, "Infos.Vibrometers.Item(1).Controllers.Item(0).Settings", exc)
        return
    if isinstance(settings_b, Lesend):
        lies_baum(b, titel_b, "Vibrometers(1).Controllers(0).Settings", settings_b, MAX_TIEFE)


def lies_psv(b: Bericht, inst: Any) -> None:
    """Liest alle Einstellungsabschnitte über ein bereits umhülltes ``AcquisitionInstance``."""
    app = inst.GetApplication(False)
    if app is None:
        raise RuntimeError("GetApplication lieferte keine Anwendung (Nothing).")
    lies_props(b, "Anwendung", "Application", app, APP_PROPS)
    acq = app.Acquisition
    lies_props(b, "Anwendung", "Acquisition", acq, ACQ_PROPS)
    props = acq.ActiveProperties
    for has, get, titel, namen in SEKTIONEN:
        lies_sektion(b, props, has, get, titel, namen)
    lies_kanaele(b, props)
    lies_generatoren(b, props)
    lies_vibrometer(b, acq, props)


# --- Umgebung (Registry, Prozessliste, COM) -----------------------------------------------
@dataclass
class Umgebung:
    """Abhängigkeiten, die Tests ersetzen; die echten Adapter stehen in ``baue_umgebung``."""

    host: str
    psv_laeuft: Callable[[], bool | None]
    dispatch: Callable[[str], Any]
    progids: Callable[[tuple[str, ...]], list[dict[str, Any]]]


def baue_umgebung() -> Umgebung:  # pragma: no cover - braucht Windows, pywin32 und PSV
    """Erzeugt die echte Umgebung (winreg, tasklist, win32com)."""
    import subprocess

    def laeuft() -> bool | None:
        try:
            ausgabe = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30
            ).stdout
        except Exception:
            return None
        return any("psv" in zeile.split(",")[0].lower() for zeile in ausgabe.splitlines())

    def dispatch(progid: str) -> Any:
        if progid != "PSV.AcquisitionInstance":
            raise VerweigertError(f"verweigert: Dispatch({progid!r})")
        import win32com.client

        return win32com.client.dynamic.Dispatch(progid)

    def progids(praefixe: tuple[str, ...]) -> list[dict[str, Any]]:
        import importlib

        winreg: Any = importlib.import_module("winreg")
        ergebnis: list[dict[str, Any]] = []
        i = 0
        while True:
            try:
                name = winreg.EnumKey(winreg.HKEY_CLASSES_ROOT, i)
            except OSError:
                break
            i += 1
            if not name.lower().startswith(tuple(p.lower() for p in praefixe)):
                continue
            eintrag: dict[str, Any] = {"progid": name}
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, name + "\\CLSID") as key:
                    eintrag["clsid"] = winreg.QueryValueEx(key, "")[0]
            except OSError as exc:
                eintrag["fehler"] = _fehlertext(exc)
            ergebnis.append(eintrag)
        return ergebnis

    return Umgebung(socket.gethostname(), laeuft, dispatch, progids)


# --- Ausgabe ------------------------------------------------------------------------------
def _zelle(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown(bericht: dict[str, Any]) -> str:
    """Erzeugt die Markdown-Fassung (Tabelle je Abschnitt) aus dem JSON-Bericht."""
    zeilen = [
        "# PSV-Einstellungen lesen (M0, nur Lesen)",
        "",
        f"Rechner: {bericht['rechnername']} · Skript {bericht['skript_version']} · "
        f"{bericht['zeitstempel_lokal']} · Status: **{bericht['status']}**",
        "",
        "Kein Befund gilt als bestätigt, bevor der Nutzer ihn bestätigt hat.",
        "",
    ]
    if bericht.get("hinweis"):
        zeilen += [f"Hinweis: {bericht['hinweis']}", ""]
    zeilen += ["## ProgIDs (Registry, V4)", "", "| ProgID | CLSID / Fehler |", "|---|---|"]
    for p in bericht["progids"]:
        zeilen.append(f"| {_zelle(p['progid'])} | {_zelle(p.get('clsid', p.get('fehler', '')))} |")
    abschnitte: dict[str, list[dict[str, Any]]] = {}
    for e in bericht["eintraege"]:
        abschnitte.setdefault(e["abschnitt"], []).append(e)
    for titel, eintraege in abschnitte.items():
        zeilen += ["", f"## {titel}", "", "| Pfad | Wert / Fehler |", "|---|---|"]
        for e in eintraege:
            inhalt = f"FEHLER {e['fehler']}" if "fehler" in e else repr(e["wert"])
            zeilen.append(f"| {_zelle(e['pfad'])} | {_zelle(inhalt)} |")
    zeilen.append("")
    return "\n".join(zeilen)


def _neue_datei(ordner: Path, stamm: str, endung: str) -> Path:
    """Liefert einen noch nicht vorhandenen Dateinamen (nie überschreiben)."""
    n = 1
    while True:
        ziel = ordner / (f"{stamm}{endung}" if n == 1 else f"{stamm}_{n}{endung}")
        if not ziel.exists():
            return ziel
        n += 1


def schreibe(ordner: Path, bericht: dict[str, Any]) -> tuple[Path, Path]:
    """Schreibt JSON und Markdown mit gemeinsamem Stamm in ``ordner`` (exklusiv, ``x``)."""
    stamm = f"psv_einstellungen_{bericht['rechnername']}_{bericht['zeitstempel_stamm']}"
    js = _neue_datei(ordner, stamm, ".json")
    md = js.with_suffix(".md")
    while md.exists():
        js = _neue_datei(ordner, stamm, ".json")
        md = js.with_suffix(".md")
    with open(js, "x", encoding="utf-8") as f:
        json.dump(bericht, f, ensure_ascii=False, indent=2)
    with open(md, "x", encoding="utf-8") as f:
        f.write(render_markdown(bericht))
    return js, md


def pruefe_ausgabeordner(pfad: str) -> Path:
    """Prüft den Ausgabeordner; Ordner unter ``PyCharmProject`` sind ausgeschlossen."""
    ordner = Path(pfad).expanduser()
    if any(teil.lower() == VERBOTENER_ORDNER for teil in ordner.resolve().parts):
        raise ValueError("--out darf nicht unter PyCharmProject liegen (Ordner des Nutzers wählen)")
    return ordner


def main(argv: Sequence[str] | None = None, env: Umgebung | None = None) -> int:
    """Einstiegspunkt. Exit-Codes: 0 gelesen, 2 Aufruffehler, 3 PSV nicht bereit, 4 Fehler."""
    parser = argparse.ArgumentParser(description="PSV-Einstellungen nur lesen (M0, PL-090)")
    parser.add_argument("--out", required=True, help="Ausgabeordner (nicht unter PyCharmProject)")
    try:
        args = parser.parse_args(argv)
        ordner = pruefe_ausgabeordner(args.out)
        ordner.mkdir(parents=True, exist_ok=True)
    except (ValueError, OSError) as exc:
        print(f"Aufruffehler: {exc}", file=sys.stderr)
        return 2
    umgebung = env if env is not None else baue_umgebung()
    jetzt = dt.datetime.now().astimezone()
    b = Bericht()
    bericht: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "skript_version": SKRIPT_VERSION,
        "zeitstempel_lokal": jetzt.isoformat(timespec="seconds"),
        "zeitstempel_stamm": jetzt.strftime("%Y-%m-%d_%H%M%S"),
        "rechnername": umgebung.host,
        "status": "laeuft",
        "hinweis": "",
        "progids": [],
        "eintraege": b.eintraege,
        "abschnitte": b.abschnitte,
    }
    code = 0
    try:
        try:
            bericht["progids"] = umgebung.progids(PROGID_PRAEFIXE)
        except Exception as exc:
            bericht["hinweis"] = f"Registry nicht lesbar: {_fehlertext(exc)}"
        laeuft = umgebung.psv_laeuft()
        if laeuft is not True:
            bericht["status"] = "psv_nicht_bereit"
            bericht["hinweis"] += (
                " Kein PSV-Prozess gefunden (oder Prozessliste nicht lesbar): "
                "PSV.AcquisitionInstance wird nicht angelegt, damit COM PSV nicht selbst startet."
            )
            code = 3
        else:
            inst = Lesend(umgebung.dispatch("PSV.AcquisitionInstance"), "AcquisitionInstance")
            if inst.IsRunning is not True:
                bericht["status"] = "psv_nicht_bereit"
                bericht["hinweis"] += " IsRunning ist nicht True; nichts gelesen."
                code = 3
            else:
                lies_psv(b, inst)
                bericht["status"] = "vollstaendig"
    except KeyboardInterrupt:
        bericht["status"] = "abgebrochen"
        code = 130
    except Exception as exc:
        bericht["status"] = "fehler"
        bericht["hinweis"] += f" {_fehlertext(exc)}"
        code = 4
    finally:
        js, md = schreibe(ordner, bericht)
        print(f"Bericht: {js}\nBericht: {md}\nStatus: {bericht['status']}")
    return code


if __name__ == "__main__":
    sys.exit(main())
