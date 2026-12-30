"""COM-Fake der PSV-Software für Adapter- und Proxy-Tests (nur Tests, Plan P2 5.3).

Vorlage ist der Fake des Erkundungswerkzeugs (``tests/tools/erkundung/fake_psv.py``), als
Kopie und erweitert um schreibende Abläufe (kein Import, ADR-009). Jeder Zugriff auf einen
Fake-Knoten steht in ``Welt.log``, unabhängig vom Aufrufprotokoll des Proxys.

Nachgebildet (Werte nach I5): Zustände, Scan per ``ScanEx`` mit Polling-Ende, ``Stop``,
Validator mit Einrasten, fehlender Validator, ``Settings.Load/Save``, COM-Ausnahmen mit
``hresult``/``excepinfo``, hängende Aufrufe.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class FakeComError(Exception):
    """Ersatz für ``pywintypes.com_error`` (``hresult``, ``excepinfo``, ``strerror``)."""

    def __init__(self, message: str = "Fehler", hresult: int = -2147352567) -> None:
        super().__init__(message)
        self.hresult = hresult
        self.excepinfo = (0, "PSV", message, None, 0, hresult)
        self.strerror = "Ausnahmefehler aufgetreten."


@dataclass
class Welt:
    """Gemeinsamer Zustand: Zugriffsprotokoll, Dateien, Fehlerinjektion, Blockaden."""

    log: list[tuple[str, str, str, tuple[Any, ...]]] = field(default_factory=list)
    dateien: set[str] = field(default_factory=set)
    fehler: dict[tuple[str, str], Exception] = field(default_factory=dict)
    blockiert: dict[tuple[str, str], threading.Event] = field(default_factory=dict)
    blockade_erreicht: threading.Event = field(default_factory=threading.Event)
    dispatches: list[str] = field(default_factory=list)

    def ops(self) -> list[str]:
        """Protokoll als ``Typ.Name:op``."""
        return [f"{k}.{n}:{o}" for k, n, o, _ in self.log]

    def schreibende(self) -> list[str]:
        """Nur Zuweisungen und Methodenaufrufe (ohne Lesen)."""
        return [f"{k}.{n}:{o}" for k, n, o, _ in self.log if o != "get"]


class _Ole:
    def __init__(self, knoten: FakeKnoten) -> None:
        self._knoten = knoten

    def GetIDsOfNames(self, name: str) -> tuple[int, ...]:  # noqa: N802 - COM-Name
        if name in self._knoten._bekannt():
            return (1,)
        raise FakeComError(f"Unbekannter Name {name}", hresult=-2147352570)


class FakeKnoten:
    """Generisches COM-Objekt mit Properties, dynamischen Gettern/Settern und Methoden."""

    def __init__(
        self,
        typ: str,
        welt: Welt,
        props: dict[str, Any] | None = None,
        methoden: dict[str, Callable[..., Any]] | None = None,
        getter: dict[str, Callable[[], Any]] | None = None,
        setter: dict[str, Callable[[Any], None]] | None = None,
    ) -> None:
        object.__setattr__(self, "_typ", typ)
        object.__setattr__(self, "_welt", welt)
        object.__setattr__(self, "_props", dict(props or {}))
        object.__setattr__(self, "_methoden", dict(methoden or {}))
        object.__setattr__(self, "_getter", dict(getter or {}))
        object.__setattr__(self, "_setter", dict(setter or {}))

    def _bekannt(self) -> set[str]:
        return set(self._props) | set(self._methoden) | set(self._getter) | set(self._setter)

    @property
    def _oleobj_(self) -> _Ole:
        return _Ole(self)

    def _betrete(self, name: str, op: str, args: tuple[Any, ...]) -> None:
        welt: Welt = self._welt
        welt.log.append((self._typ, name, op, args))
        ereignis = welt.blockiert.get((self._typ, name))
        if ereignis is not None:
            welt.blockade_erreicht.set()
            ereignis.wait(timeout=10)
        fehler = welt.fehler.get((self._typ, name))
        if fehler is not None:
            raise fehler

    def __getattr__(self, name: str) -> Any:
        if name in self._getter:
            self._betrete(name, "get", ())
            return self._getter[name]()
        if name in self._props:
            self._betrete(name, "get", ())
            return self._props[name]
        if name in self._methoden:
            methode = self._methoden[name]

            def aufruf(*args: Any) -> Any:
                self._betrete(name, "call", args)
                return methode(*args)

            return aufruf
        raise AttributeError(name)

    def __setattr__(self, name: str, value: Any) -> None:
        self._betrete(name, "set", (value,))
        if name in self._setter:
            self._setter[name](value)
        else:
            self._props[name] = value


def _naechster(werte: tuple[Any, ...], wert: Any) -> Any:
    return min(werte, key=lambda w: abs(w - wert))


STANDARD_3D: dict[str, Any] = {
    "Valid": True,
    "CurrentQuality": 0.001,
    "TargetQuality": 0.002,
    "PositionUncertainty": 0.0005,
    "AngleUncertainty": 0.01,
}
"""Testwerte eines 3D-Abgleichs im Fake (erfunden, keine Gerätewerte)."""

STANDARD_2D: dict[str, Any] = {"Valid": True, "ScanHeadDistance": 1.0}
"""Testwerte eines 2D-Abgleichs im Fake (erfunden, keine Gerätewerte)."""


@dataclass
class FakePsv:
    """Zugriff auf die Knoten des Fakes und auf seinen Scan-Zustand."""

    welt: Welt
    inst: FakeKnoten
    app: FakeKnoten
    acq: FakeKnoten
    settings: FakeKnoten
    props: FakeKnoten
    fft: FakeKnoten
    avg: FakeKnoten
    zustand: int = 0
    scan_rest: int = 0
    stop_wirkt: bool = True
    scan_polls: int = 2
    anlauf_polls: int | None = 0
    """Zustandsabfragen nach ``ScanEx`` mit „Stopped“ und ohne Datei; ``None``: läuft nie an."""
    datei_erst_am_ende: bool = False
    echte_dateien: bool = False
    """``True``: ``ScanEx`` legt die Scandatei wirklich an (für die ganze Sitzung)."""
    scan_wartet: bool = False
    datei_bei_scan_ex: bool = False
    """``True``: Die Datei entsteht schon in ``ScanEx``, auch wenn der Scan erst später anläuft."""
    nach_scan_ex: BaseException | None = None
    """Ausnahme, die ``ScanEx`` wirft, **nachdem** der Scan angenommen ist."""
    scan_ex_blockiert: bool = False
    """``True``: ``ScanEx`` kehrt erst nach dem Scan zurück (Datei fertig, „Stopped“)."""
    vor_scan_zustand: int = 0
    """Zustand bis zum Anlaufen (0 ``Stopped``, sonst z. B. Autofokus)."""
    start_polls: int | None = 0
    """Zustandsabfragen nach ``Start`` mit „Stopped“; ``None``: läuft nie an."""
    nach_start: BaseException | None = None
    """Ausnahme, die ``Start`` wirft, nachdem die Dauermessung angenommen ist."""
    start_wartet: bool = False
    generator: FakeKnoten | None = None
    generator_je_set: dict[str, dict[str, Any]] = field(default_factory=dict)
    """Dateiname der ``.set`` → Generatorfelder, die ``Settings.Load`` setzt (Annahme)."""
    generator_folgt_scan: bool = False
    """``True``: Ein aktiver Generator gibt vom Scanstart bis zum Scanende aus (Annahme)."""
    generator_bleibt_an: bool = False
    """``True``: Nach dem Scanstart bleibt ``GeneratorsOn`` ``True``, auch nach Abschalten."""
    geladen: list[tuple[str, int]] = field(default_factory=list)
    gespeichert: list[str] = field(default_factory=list)
    gestartet: bool = False
    starts: list[int] = field(default_factory=list)
    kanaele: list[FakeKnoten] = field(default_factory=list)
    trigger: FakeKnoten | None = None
    general: FakeKnoten | None = None
    se: FakeKnoten | None = None
    vib: dict[str, dict[str, FakeKnoten]] = field(default_factory=dict)
    """Vibrometer-Knoten je Weg (``"A"``/``"B"``): ``settings``, ``quantity``, ``tracking``."""
    filter_typen: dict[str, int] = field(default_factory=dict)
    """ProgID → COM-Filtertyp für ``FakeBindung.dispatch`` (Test trägt Zuordnung ein)."""
    erzeugte_filter: list[FakeKnoten] = field(default_factory=list)


def baue_psv(
    welt: Welt,
    *,
    laeuft: bool = True,
    zustand: int = 0,
    app_modus: int = 1,
    unterdrueckt: bool = True,
    validator: bool = True,
    scan_polls: int = 2,
    hardware: bool = True,
    bandbreiten_hz: tuple[float, ...] = (1250.0, 2500.0, 5000.0, 6250.0, 10000.0),
    linien: tuple[int, ...] = (100, 200, 400, 800, 1600, 3200),
    dateiname_echo: Callable[[str], str] | None = None,
    end_ignorieren: bool = False,
    stufen_roh: Any = None,
    has_alignments: bool = True,
    alignments_3d: Sequence[dict[str, Any] | None] | None = None,
    alignments_2d: Sequence[dict[str, Any] | None] | None = None,
    count_3d: Any = None,
    count_2d: Any = None,
    vibrometer: str = "",
    messbereiche: tuple[str, ...] = ("1 m/s", "2 m/s", "10 m/s"),
    tracking_bereiche: tuple[str, ...] = ("Aus", "Schmal", "Breit"),
    eingangsbereich_fehler: tuple[int, ...] = (),
) -> FakePsv:
    """Baut einen Fake-PSV im Erfassungsmodus (FFT), Werte nach I5 Abschnitt 2/8.

    ``vibrometer``: ``"A"`` (Weg A), ``"B"`` (Weg B) oder ``"AB"`` baut die Vibrometerstruktur
    (erfundene Struktur nach O15 2.8; am Gerät ungeprüft). ``eingangsbereich_fehler`` nennt
    Kanäle, deren ``InputRange``-Zuweisung mit einem COM-Fehler scheitert.
    """
    fft_werte: dict[str, Any] = {
        "Bandwidth": 5000.0,
        "StartFrequency": 0.0,
        "EndFrequency": 5000.0,
        "Lines": 400,
        "Overlap": 0.0,
        "SampleFrequency": 12500.0,
        "SampleResolution": 12.5,
        "SampleTime": 0.08,
    }

    def validator_neu() -> FakeKnoten:
        staging = {
            "Bandwidth": fft_werte["Bandwidth"],
            "Lines": fft_werte["Lines"],
            "StartFrequency": fft_werte["StartFrequency"],
            "EndFrequency": fft_werte["EndFrequency"],
            "Overlap": fft_werte["Overlap"],
        }

        def setze_bw(wert: float) -> None:
            staging["Bandwidth"] = _naechster(bandbreiten_hz, wert)

        def setze_start(wert: float) -> None:
            staging["StartFrequency"] = wert

        def setze_end(wert: float) -> None:
            if not end_ignorieren:
                staging["EndFrequency"] = wert

        def setze_linien(wert: int) -> None:
            staging["Lines"] = _naechster(linien, wert)

        def setze_overlap(wert: float) -> None:
            staging["Overlap"] = wert

        return FakeKnoten(
            "FftValidator",
            welt,
            props={
                "AvailableBandwidths": bandbreiten_hz if stufen_roh is None else stufen_roh,
                "AvailableLines": linien,
            },
            getter={
                "Bandwidth": lambda: staging["Bandwidth"],
                "Lines": lambda: staging["Lines"],
                "StartFrequency": lambda: staging["StartFrequency"],
                "EndFrequency": lambda: staging["EndFrequency"],
                "Overlap": lambda: staging["Overlap"],
            },
            setter={
                "Overlap": setze_overlap,
                "Bandwidth": setze_bw,
                "Lines": setze_linien,
                "StartFrequency": setze_start,
                "EndFrequency": setze_end,
            },
        )

    def uebernehme(v: FakeKnoten) -> None:
        fft_werte["Bandwidth"] = v.Bandwidth
        fft_werte["Lines"] = v.Lines
        fft_werte["StartFrequency"] = v.StartFrequency
        fft_werte["EndFrequency"] = v.EndFrequency
        fft_werte["Overlap"] = v.Overlap

    def setze_fft(name: str, raster: tuple[Any, ...]) -> Callable[[Any], None]:
        def setzen(wert: Any) -> None:
            fft_werte[name] = _naechster(raster, wert)

        return setzen

    def lies_fft(name: str) -> Callable[[], Any]:
        return lambda: fft_werte[name]

    fft_getter: dict[str, Callable[[], Any]] = {n: lies_fft(n) for n in fft_werte}
    fft_setter: dict[str, Callable[[Any], None]] = {
        "Bandwidth": setze_fft("Bandwidth", bandbreiten_hz),
        "Lines": setze_fft("Lines", linien),
        "StartFrequency": lambda wert: fft_werte.__setitem__("StartFrequency", wert),
        "EndFrequency": lambda wert: fft_werte.__setitem__("EndFrequency", wert),
    }
    if validator:
        fft_getter["FftAcqPropertiesValidator"] = validator_neu
        fft_setter["FftAcqPropertiesValidator"] = uebernehme
    fft = FakeKnoten("FftProperties", welt, getter=fft_getter, setter=fft_setter)

    mittel: dict[str, Any] = {"Type": 2, "Count": 10}

    def setze_anzahl(wert: int) -> None:
        if not 3 <= wert <= 10000:
            raise FakeComError("Der Wert liegt außerhalb des gültigen Bereichs.")
        mittel["Count"] = wert

    def setze_typ(wert: int) -> None:
        mittel["Type"] = wert

    avg = FakeKnoten(
        "AverageProperties",
        welt,
        getter={"Type": lambda: mittel["Type"], "Count": lambda: mittel["Count"]},
        setter={"Type": setze_typ, "Count": setze_anzahl},
    )
    general = FakeKnoten(
        "GeneralProperties",
        welt,
        {
            "AutoRemeasure": False,
            "AutoRemeasureAutoRange": False,
            "SaveTimeDataForScan": False,
            "PrincipalComponentAnalysis": False,
            "IsAutoRemeasurePossible": True,
        },
    )
    trigger = FakeKnoten(
        "TriggerProperties",
        welt,
        {
            "Source": 0,
            "Edge": 0,
            "Level": 10.0,
            "PreTrigger": 0.0,
            "PhaseFromRef": True,
            "AnalogSourceChannel": 1,
            "PreTriggerMin": -100.0,
            "PreTriggerMax": 100.0,
            "PreTriggerPossible": True,
        },
    )
    se = FakeKnoten("SEProperties", welt, {"Mode": 0, "SpeckleTracking": False})
    kanal_werte = {
        "Active": True,
        "Reference": False,
        "Quantity": 13,
        "Unit": "m/s",
        "InputRange": 10.0,
        "Calibration": 0.05,
        "DirectionOfVibration": 6,
        "WindowFunction": 7,
        "SignalDelay": 0.0013336,
        "ShortName": "V",
        "ReferencePointIndex": 1,
        "InputCoupling": 0,
        "InputImpedance": 0,
        "ICPInput": False,
        "DifferentialInput": False,
        "IntDiffPhysicalQuantity": 0,
        "SEActive": False,
        "WindowFunctionParams": (10.0,),
        "WindowFunctionRMSCorrection": 1.0,
    }

    def filter_keiner() -> FakeKnoten:
        return FakeKnoten("DigitalFilter", welt, {"Type": 4, "Name": "None"})

    def kanal_neu(i: int) -> FakeKnoten:
        setter: dict[str, Callable[[Any], None]] = {}
        if i in eingangsbereich_fehler:

            def verweigere(wert: Any) -> None:
                raise FakeComError("Der Kanal unterstützt keinen Eingangsbereich.")

            setter["InputRange"] = verweigere
        return FakeKnoten(
            "Channel",
            welt,
            {"Name": f"Vib {i}", **kanal_werte, "DigitalFilter": filter_keiner()},
            setter=setter,
        )

    kanaele_liste = [kanal_neu(i) for i in (1, 2)]

    def kanal(index: int) -> FakeKnoten:
        return kanaele_liste[index - 1]

    kanaele = FakeKnoten("ChannelsProperties", welt, {"Count": 2}, {"Item": kanal})
    waveform = FakeKnoten("Waveform", welt, {"Type": 7, "Name": "Periodic Chirp"})
    generator = FakeKnoten(
        "Generator",
        welt,
        {
            "Active": False,
            "Amplitude": 0.5,
            "Offset": 0.0,
            "SteadyStateTime": 0.0,
            "Waveform": waveform,
        },
    )
    generatoren = FakeKnoten(
        "GeneratorsProperties", welt, {"Count": 1}, {"Item": lambda i: generator}
    )
    props = FakeKnoten(
        "AcquisitionProperties",
        welt,
        {
            "HasGeneralProperties": True,
            "HasAverageProperties": True,
            "HasFftProperties": True,
            "HasChannelsProperties": True,
            "HasGeneratorsProperties": True,
            "HasTriggerProperties": True,
            "HasSignalEnhancementProperties": True,
            "FftProperties": fft,
            "AverageProperties": avg,
            "GeneralProperties": general,
            "TriggerProperties": trigger,
            "SignalEnhancementProperties": se,
            "ChannelsProperties": kanaele,
            "GeneratorsProperties": generatoren,
        },
    )
    hw = FakeKnoten(
        "Hardware",
        welt,
        {
            "TedsSensors": ("Sensor A",),
            "AcqBoardName": "PCI-4461",
            "AcqBoardFirmwareVersion": "1.0",
            "FrontEnd": 124,
            "FrontEndFirmwareVersion": "2.1",
            "GeneratorName": "Gen",
            "ScanHeadType": 23,
            "SensorHeadNames": ("Top", "Left", "Right"),
            "SensorHeadSerialNumbers": ("1", "2", "3"),
            "SensorHeadVersions": ("a", "b", "c"),
        },
    )
    messpunkte = FakeKnoten("MeasPoints", welt, {"Count": 9})

    def sammlung(
        typ: str,
        elemente: Sequence[dict[str, Any] | None],
        standard: dict[str, Any],
        count: Any,
    ) -> FakeKnoten:
        def item(index: int) -> FakeKnoten | None:
            roh = elemente[index - 1] if index - 1 < len(elemente) else standard
            return None if roh is None else FakeKnoten(typ, welt, dict(roh))

        anzahl = len(elemente) if count is None else count
        return FakeKnoten(f"{typ}s", welt, {"Count": anzahl}, {"Item": item})

    ausrichtungen = FakeKnoten(
        "Alignments",
        welt,
        {
            "Alignments3D": sammlung(
                "Alignment3D",
                [STANDARD_3D] if alignments_3d is None else alignments_3d,
                STANDARD_3D,
                count_3d,
            ),
            "Alignments2D": sammlung(
                "Alignment2D",
                [STANDARD_2D] if alignments_2d is None else alignments_2d,
                STANDARD_2D,
                count_2d,
            ),
        },
    )
    infos = FakeKnoten(
        "Infos",
        welt,
        {
            "HasHardware": hardware,
            "Hardware": hw,
            "HasMeasPoints": True,
            "MeasPoints": messpunkte,
            "HasAlignments": has_alignments,
            "Alignments": ausrichtungen,
        },
    )
    vib: dict[str, dict[str, FakeKnoten]] = {}

    def bereichsliste(typ: str, element: str, namen: tuple[str, ...]) -> FakeKnoten:
        # Polytec-IO-Sammlungen: Item 0-basiert (Annahme, am Gerät ungeprüft)
        return FakeKnoten(
            typ,
            welt,
            {"Count": len(namen)},
            {"Item": lambda i: FakeKnoten(element, welt, {"Name": namen[i]})},
        )

    def vib_einstellungen() -> dict[str, FakeKnoten]:
        quantity = FakeKnoten(
            "QuantitySettings",
            welt,
            {
                "Range": messbereiche[0],
                "BandwidthRange": "Standard",
                "MaxVelocityRange": "Standard",
                "Overrun": 0,
            },
        )
        tracking = FakeKnoten("TrackingFilterSettings", welt, {"Range": tracking_bereiche[0]})
        hochpass = FakeKnoten("FilterSettings", welt, {"Range": "Aus"})
        settings = FakeKnoten(
            "ControllerSettings",
            welt,
            {
                "DecoderClearMode": 0,
                "QuantitySettingsCollection": FakeKnoten(
                    "QuantitySettingsCollection",
                    welt,
                    methoden={"ByKey": lambda k: quantity if k == 24 else None},
                ),
                "FilterSettingsCollection": FakeKnoten(
                    "FilterSettingsCollection",
                    welt,
                    methoden={"ByKey": lambda k: {3: tracking, 0: hochpass, 1: hochpass}.get(k)},
                ),
            },
        )
        return {"settings": settings, "quantity": quantity, "tracking": tracking}

    if vibrometer:
        gruppe_props: dict[str, Any] = {}
        for weg in vibrometer:
            vib[weg] = vib_einstellungen()
        if "A" in vib:
            eintrag = FakeKnoten(
                "VibrometerProperties", welt, {"VibControllerSettings": vib["A"]["settings"]}
            )
            props._props["HasVibrometersProperties"] = True
            props._props["VibrometersProperties"] = FakeKnoten(
                "VibrometersProperties", welt, {"Count": 1}, {"Item": lambda i: eintrag}
            )
        regler_settings = (vib.get("B") or vib["A"])["settings"]
        regler = FakeKnoten("Controller", welt, {"Settings": regler_settings})
        gruppe_props = {
            "Controllers": FakeKnoten(
                "Controllers", welt, {"Count": 1}, {"Item": lambda i: regler}
            ),
            "Quantities": FakeKnoten(
                "QuantityCollection",
                welt,
                methoden={
                    "ByKey": lambda k: FakeKnoten(
                        "Quantity",
                        welt,
                        {"Ranges": bereichsliste("DecoderRanges", "DecoderRange", messbereiche)},
                    )
                },
            ),
            "Filters": FakeKnoten(
                "FilterCollection",
                welt,
                methoden={
                    "ByKey": lambda k: FakeKnoten(
                        "Filter",
                        welt,
                        {"Ranges": bereichsliste("FilterRanges", "FilterRange", tracking_bereiche)},
                    )
                },
            ),
        }
        gruppe = FakeKnoten("ControllerGroup", welt, gruppe_props)
        infos._props["HasVibrometers"] = True
        infos._props["Vibrometers"] = FakeKnoten(
            "VibrometerGroups", welt, {"Count": 1}, {"Item": lambda i: gruppe}
        )
    psv_ref: list[FakePsv] = []

    def state() -> int:
        psv = psv_ref[0]
        if psv.start_wartet:
            if psv.start_polls == 0:
                psv.start_wartet = False
                psv.zustand = 2
            elif psv.start_polls is not None:
                psv.start_polls -= 1
            return psv.zustand
        if psv.scan_wartet:
            if not psv.anlauf_polls:
                if psv.anlauf_polls == 0:
                    beginne_scan()
                return psv.zustand
            psv.anlauf_polls -= 1
            return psv.vor_scan_zustand or psv.zustand
        elif psv.zustand == 3 and psv.scan_rest > 0:
            psv.scan_rest -= 1
            if psv.scan_rest == 0:
                psv.zustand = 0
                generator_aus()
                if psv.datei_erst_am_ende:
                    schreibe_datei()
        return psv.zustand

    def schreibe_datei() -> None:
        welt.dateien.add(acq_werte["ScanFileName"])
        if psv_ref[0].echte_dateien:
            Path(acq_werte["ScanFileName"]).write_bytes(b"FAKE-SVD")

    def generator_aus() -> None:
        if psv_ref[0].generator_folgt_scan and not psv_ref[0].generator_bleibt_an:
            acq_werte["GeneratorsOn"] = False

    def beginne_scan() -> None:
        psv = psv_ref[0]
        if psv.generator_folgt_scan and generator._props["Active"] is True:
            acq_werte["GeneratorsOn"] = True
        psv.scan_wartet = False
        psv.zustand = 3
        psv.scan_rest = psv.scan_polls
        if not psv.datei_erst_am_ende:
            schreibe_datei()

    def scan_ex(modus: int, caps: int) -> None:
        psv = psv_ref[0]
        if psv.scan_ex_blockiert:
            schreibe_datei()
        elif psv.anlauf_polls == 0:
            beginne_scan()
        else:
            psv.scan_wartet = True
            if psv.datei_bei_scan_ex:
                schreibe_datei()
        if psv.nach_scan_ex is not None:
            raise psv.nach_scan_ex

    def stop() -> None:
        psv = psv_ref[0]
        if psv.stop_wirkt:
            psv.zustand = 0
            generator_aus()

    acq_werte: dict[str, Any] = {"ScanFileName": "", "Mode": 1, "GeneratorsOn": False}

    def start(modus: int) -> None:
        psv = psv_ref[0]
        psv.starts.append(modus)
        if psv.start_polls == 0:
            psv.zustand = 2  # Dauermessung
        else:
            psv.start_wartet = True
        if psv.nach_start is not None:
            raise psv.nach_start

    def setze_generatorson(wert: bool) -> None:
        if wert or not psv_ref[0].generator_bleibt_an:
            acq_werte["GeneratorsOn"] = wert

    def setze_dateiname(wert: str) -> None:
        acq_werte["ScanFileName"] = dateiname_echo(wert) if dateiname_echo else wert

    acq = FakeKnoten(
        "Acquisition",
        welt,
        {"ActiveProperties": props, "Infos": infos},
        {"ScanEx": scan_ex, "Stop": stop, "Start": start},
        getter={
            "State": state,
            "ScanFileName": lambda: acq_werte["ScanFileName"],
            "Mode": lambda: acq_werte["Mode"],
            "GeneratorsOn": lambda: acq_werte["GeneratorsOn"],
        },
        setter={"ScanFileName": setze_dateiname, "GeneratorsOn": setze_generatorson},
    )

    def load(pfad: str, maske: int) -> None:
        psv_ref[0].geladen.append((pfad, maske))
        generator._props.update(psv_ref[0].generator_je_set.get(Path(pfad).name, {}))

    def save(pfad: str) -> None:
        psv_ref[0].gespeichert.append(pfad)
        welt.dateien.add(pfad)

    settings = FakeKnoten("Settings", welt, methoden={"Load": load, "Save": save})
    app = FakeKnoten(
        "Application",
        welt,
        {
            "Version": "10.4.0.0-FAKE",
            "Mode": app_modus,
            "SuppressMessagesForAutomation": unterdrueckt,
            "WarningLevel": 1,
            "Acquisition": acq,
            "Settings": settings,
        },
    )

    def get_application(erzeugen: bool, zeitlimit_ms: int = 10000) -> FakeKnoten:
        if erzeugen:
            psv_ref[0].gestartet = True
        return app

    inst = FakeKnoten(
        "AcquisitionInstance", welt, {"IsRunning": laeuft}, {"GetApplication": get_application}
    )
    psv = FakePsv(
        welt=welt,
        inst=inst,
        app=app,
        acq=acq,
        settings=settings,
        props=props,
        fft=fft,
        avg=avg,
        zustand=zustand,
        scan_polls=scan_polls,
        kanaele=kanaele_liste,
        trigger=trigger,
        general=general,
        se=se,
        vib=vib,
        generator=generator,
    )
    psv_ref.append(psv)
    return psv


class FakeBindung:
    """Attrappe der :class:`ComBindung`: Prozessprüfung und ``Dispatch`` gegen den Fake.

    ``prozess``: ``True`` = PSV-Treffer, ``False`` = keiner, ``None`` = nicht ermittelbar,
    oder ein Tupel von Abbildnamen. ``fehler`` ordnet Methodennamen eine Ausnahme zu.
    """

    def __init__(self, psv: FakePsv, *, prozess: bool | tuple[str, ...] | None = True) -> None:
        self.psv = psv
        self.prozess = prozess
        self.init = 0
        self.ende = 0
        self.fehler: dict[str, Exception] = {}
        self.beim_aufruf: Callable[[str], None] | None = None
        self.registriert: bool | None = True  # Ergebnis der Registry-Prüfung der ProgID
        self.registry_abfragen: list[str] = []

    def _betrete(self, name: str) -> None:
        if self.beim_aufruf is not None:
            self.beim_aufruf(name)
        if name in self.fehler:
            raise self.fehler[name]

    def initialisiere_thread(self) -> None:
        self._betrete("initialisiere_thread")
        self.init += 1

    def beende_thread(self) -> None:
        self._betrete("beende_thread")
        self.ende += 1

    def psv_prozesse(self) -> tuple[str, ...] | None:
        self._betrete("psv_prozesse")
        if self.prozess is None or isinstance(self.prozess, tuple):
            return self.prozess
        return ("PSV.exe",) if self.prozess else ()

    def progid_registriert(self, progid: str) -> bool | None:
        self._betrete("progid_registriert")
        self.registry_abfragen.append(progid)
        return self.registriert

    def dispatch(self, progid: str) -> object:
        if "dispatch" in self.fehler:  # ohne ``beim_aufruf`` (Wächtertest zählt Namen)
            raise self.fehler["dispatch"]
        self.psv.welt.dispatches.append(progid)
        if progid in self.psv.filter_typen:
            neu = FakeKnoten(
                "NeuesDigitalFilter",
                self.psv.welt,
                {"Type": self.psv.filter_typen[progid], "Name": progid, "Quality": 0},
            )
            self.psv.erzeugte_filter.append(neu)
            return neu
        assert progid == "PSV.AcquisitionInstance"
        return self.psv.inst
