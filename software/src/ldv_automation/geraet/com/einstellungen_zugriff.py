"""Lesen und Schreiben der Messeinstellungen über den Whitelist-Proxy (R-090, PL-090 M2).

Die Schlüssel stammen aus dem Einstellungskatalog
(:data:`~ldv_automation.domaene.einstellungen.EINSTELLUNGSKATALOG`). Dieses Modul bildet sie auf
COM-Zugriffe ab; die Schnittstellenmethoden ``setze_parameter``/``lies_parameter`` des Adapters
bleiben dünn. Jeder COM-Zugriff läuft über die Whitelist (Default deny); dieses Modul hält
keine rohen COM-Objekte.

Regeln
------
* **Vorprüfung ohne Gerät** (:meth:`EinstellungsZugriff.pruefe_vorab`): unbekannte Schlüssel,
  Anzeigefelder, Generatorfelder und Werte außerhalb von Typ/Bereich/Enum scheitern, bevor
  etwas geschrieben wird. Listen, die nur das Gerät kennt (Bandbreiten, Linien, Messbereiche),
  werden erst beim Schreiben geprüft (fail-closed: ist die Liste nicht lesbar, wird nicht
  geschrieben).
* **Reihenfolge** nach den Abhängigkeiten des Katalogs (Modus, Bandbreite, Linien, Von/Bis,
  Vibrometerbereich). Die FFT-Felder werden gemeinsam im Validator vorbereitet und atomar
  übernommen (S3); alle anderen Felder einzeln geschrieben (nicht atomar).
* **Fehler je Feld**: Ein Fehler an einem Feld (z. B. ``InputRange`` am Vibrometerkanal) hält
  die übrigen Felder nicht an. Felder, deren Voraussetzung (``abhaengig_von``) im selben Aufruf
  gescheitert ist, werden nicht geschrieben ("übersprungen"). Gemeldet wird gesammelt.
* **Rücklesen**: Jedes schreibbare Feld ist über :meth:`EinstellungsZugriff.lies` lesbar; der
  Aufrufer vergleicht Soll und Ist (PSV kann Werte still ändern oder einrasten).
* **Digitalfilter**: Ein Filter wird immer als vollständiges, neu erzeugtes Objekt zugewiesen
  (BEM ``ChannelAcqProperties.DigitalFilter``). Die ProgIDs sind Konfiguration und am Gerät
  ungeprüft; ohne ProgID ist der Filter nicht schreibbar.
* **Vibrometer**: Weg A (``VibrometersProperties.Item(1).VibControllerSettings``) oder Weg B
  (``Infos.Vibrometers.Item(1).Controllers.Item(0).Settings``), je nach Konfiguration; welcher
  in der Erfassung wirkt, ist am Gerät **ungeprüft** (O15 2.8, M0/V2). Vorgabe ist ``AUS``:
  die Felder sind dann nicht lesbar und nicht schreibbar. Die Bereichslisten stammen aus
  ``Infos.Vibrometers``; die Indexbasis der Polytec-IO-Sammlungen (0-basiert wie ``IndexOf``)
  ist **ungeprüft**.
* **Generator**: Alle ``generator.*``-Felder sind hier weder schreib- noch lesbar (erst M8).
"""

from __future__ import annotations

import enum
import functools
import math
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field, replace

from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG,
    EinstellungsSpec,
    EinstellungsWert,
    GeraeteStufen,
)
from ldv_automation.domaene.parameter import (
    Parameterkatalog,
    ParameterWert,
    ist_stufe,
    stufen_text,
)
from ldv_automation.geraet.com.konstanten import (
    BANDFILTER,
    DIGITAL_FILTER_NAMEN,
    DigitalFilterType,
    VibFilterType,
    VibQuantityType,
)
from ldv_automation.geraet.com.richtlinie import ganzzahl_oder_none
from ldv_automation.geraet.com.whitelist import (
    ComFehler,
    ProxyKontext,
    Richtlinie,
    WhitelistProxy,
    oeffne,
)
from ldv_automation.geraet.schnittstelle import (
    EinstellungsFehler,
    GeraeteFehler,
    VerweigertFehler,
    ZeitlimitFehler,
)

MAX_BEREICHE = 64
"""Schutzgrenze: höchstens so viele Bereichsnamen werden je Liste gelesen (Ressourcenschranke
des Adapters, **kein** Gerätewert)."""

_FELDFEHLER = (ComFehler, GeraeteFehler)
"""Ausnahmen, die ein einzelnes Feld scheitern lassen."""

_DURCHREICHEN = (ZeitlimitFehler, VerweigertFehler, PermissionError)
"""Nie sammeln: hängender Aufruf und Whitelist-Verweigerung (Sicherheitsereignis) gehen
unverändert an den Aufrufer (der Adapter wandelt ``PermissionError`` in ``VerweigertFehler``)."""

_GRUPPEN: dict[str, tuple[str, str]] = {
    "fft": ("FftProperties", "HasFftProperties"),
    "mittelung": ("AverageProperties", "HasAverageProperties"),
    "allgemein": ("GeneralProperties", "HasGeneralProperties"),
    "trigger": ("TriggerProperties", "HasTriggerProperties"),
    "se": ("SignalEnhancementProperties", "HasSignalEnhancementProperties"),
}
"""COM-Gruppe des Katalogs → (Objekt, Has-Property) in ``AcquisitionProperties``."""

_FILTER_FELDER = (
    "filter_typ",
    "filter_guete",
    "filter_eckfrequenz_hz",
    "filter_eckfrequenz2_hz",
)
_KANAL_VORLAGE = "kanal.<i>."
_VIB_FILTERSCHLUESSEL = {
    "vibrometer.trackingfilter": VibFilterType.TRACKING,
    "vibrometer.hochpass": VibFilterType.HIGH_PASS,
    "vibrometer.tiefpass": VibFilterType.LOW_PASS,
}
_VIB_QUANTITAET = {
    "vibrometer.messbereich": "Range",
    "vibrometer.bandbreitenbereich": "BandwidthRange",
    "vibrometer.max_geschwindigkeit": "MaxVelocityRange",
    "vibrometer.overrun": "Overrun",
}


class VibrometerWeg(enum.Enum):
    """Zugriffsweg auf die Vibrometer-Einstellungen (O15 2.8; am Gerät ungeprüft)."""

    AUS = "aus"
    """Kein Zugriff: Vibrometerfelder sind weder lesbar noch schreibbar (Vorgabe)."""
    PROPERTIES = "properties"
    """Weg A: ``ActiveProperties.VibrometersProperties.Item(1).VibControllerSettings``."""
    CONTROLLER = "controller"
    """Weg B: ``Infos.Vibrometers.Item(1).Controllers.Item(0).Settings``."""
    AUTO = "auto"
    """Weg A, wenn nicht verfügbar Weg B."""


# --- Wandlung COM <-> Katalog -------------------------------------------------------------


def als_ganzzahl(wert: object, pfad: str) -> int:
    """COM-Wert als ``int`` (ganzzahliger ``float`` zulässig, wie S7); sonst Fehler."""
    zahl = ganzzahl_oder_none(wert)
    if zahl is not None:
        return zahl
    raise GeraeteFehler(f"{pfad}: Ganzzahl erwartet, erhalten {wert!r}", methode=pfad)


def als_float(wert: object, pfad: str) -> float:
    """COM-Wert als ``float`` (``bool`` und Nicht-Zahlen sind Fehler)."""
    if isinstance(wert, int | float) and not isinstance(wert, bool):
        return float(wert)
    raise GeraeteFehler(f"{pfad}: Zahl erwartet, erhalten {wert!r}", methode=pfad)


def stufen_aus_roh(roh: object, pfad: str) -> tuple[float, ...]:
    """Wandelt ``AvailableBandwidths`` strikt in ``tuple[float, ...]`` (Hz).

    Raises
    ------
    GeraeteFehler
        Wenn ``roh`` kein Tupel bzw. keine Liste endlicher Zahlen > 0 oder leer ist
        (fail-closed, keine Ersatzliste).
    """
    if not isinstance(roh, tuple | list) or not roh:
        raise GeraeteFehler(f"{pfad}: nichtleere Liste erwartet, erhalten {roh!r}", methode=pfad)
    stufen: list[float] = []
    for element in roh:
        zahl = als_float(element, pfad)
        if not math.isfinite(zahl) or zahl <= 0.0:
            raise GeraeteFehler(
                f"{pfad}: endliche Bandbreite > 0 erwartet, erhalten {element!r}", methode=pfad
            )
        stufen.append(zahl)
    return tuple(stufen)


def _ganzzahl_liste(roh: object, pfad: str) -> tuple[int, ...]:
    if not isinstance(roh, tuple | list) or not roh:
        raise GeraeteFehler(f"{pfad}: nichtleere Liste erwartet, erhalten {roh!r}", methode=pfad)
    return tuple(als_ganzzahl(x, pfad) for x in roh)


def _text(roh: object, pfad: str) -> str:
    """Anzeigetext aus einfachen COM-Werten (Text, Zahl, Wahrheitswert, Liste davon)."""
    if isinstance(roh, str):
        return roh
    if isinstance(roh, bool | int | float):
        return str(roh)
    if isinstance(roh, tuple | list):
        return ", ".join(_text(x, pfad) for x in roh)
    raise GeraeteFehler(f"{pfad}: Text erwartet, erhalten {roh!r}", methode=pfad)


def com_zu_katalog(
    spec: EinstellungsSpec, roh: object, pfad: str, *, anzeige: bool
) -> ParameterWert:
    """COM-Wert → Katalogwert (Enum-Name, ``bool``, ``int``, ``float``, Text).

    ``float_liste`` (Fensterparameter) wird als Text ``"10.0, 5.0"`` geliefert (die
    Schnittstelle kennt keine Listen). Strikt, außer bei ``anzeige`` für Text.

    Raises
    ------
    GeraeteFehler
        Bei falschem Typ oder unbekanntem Enum-Wert.
    """
    if spec.typ == "bool":
        if isinstance(roh, bool):
            return roh
        raise GeraeteFehler(f"{pfad}: Wahrheitswert erwartet, erhalten {roh!r}", methode=pfad)
    if spec.typ == "enum":
        name = spec.enum_name(als_ganzzahl(roh, pfad))
        if name is None:
            raise GeraeteFehler(f"{pfad}: unbekannter Wert {roh!r}", methode=pfad)
        return name
    if spec.typ == "int":
        return als_ganzzahl(roh, pfad)
    if spec.typ == "float":
        return als_float(roh, pfad)
    if spec.typ == "float_liste":
        if not isinstance(roh, tuple | list):
            raise GeraeteFehler(f"{pfad}: Liste erwartet, erhalten {roh!r}", methode=pfad)
        return ", ".join(repr(als_float(x, pfad)) for x in roh)
    if anzeige:
        return _text(roh, pfad)
    if isinstance(roh, str):
        return roh
    raise GeraeteFehler(f"{pfad}: Text erwartet, erhalten {roh!r}", methode=pfad)


def katalog_zu_com(spec: EinstellungsSpec, wert: EinstellungsWert) -> bool | int | float | str:
    """Katalogwert → COM-Wert (Enum-Name → COM-Ganzzahl, sonst unverändert)."""
    if spec.typ == "enum":
        assert isinstance(wert, str)
        return spec.com_wert(wert)
    if spec.typ == "bool":
        assert isinstance(wert, bool)
        return wert
    if isinstance(wert, tuple):  # nur float_liste, nie schreibbar
        raise ValueError(f"Einstellung '{spec.schluessel}': Liste nicht schreibbar")
    return wert


# --- Zustand eines Aufrufs ------------------------------------------------------------------


@dataclass(frozen=True)
class Auftrag:
    """Ein aufgelöster Schlüssel: Katalogeintrag, Kanalindex (1-basiert) und Sollwert."""

    schluessel: str
    spec: EinstellungsSpec
    kanal: int | None
    wert: EinstellungsWert | None = None


@dataclass(frozen=True)
class FeldFehler:
    """Fehler eines Feldes mit den Einzelheiten für das Protokoll."""

    text: str
    methode: str | None = None
    argumente: tuple[object, ...] = ()
    hresult: int | None = None
    excepinfo: str | None = None


def feldfehler(exc: Exception) -> FeldFehler:
    """Wandelt eine Feldausnahme (:data:`_FELDFEHLER`) in einen :class:`FeldFehler`."""
    if isinstance(exc, ComFehler):
        return FeldFehler(exc.text, exc.pfad, exc.argumente, exc.hresult, exc.excepinfo)
    if isinstance(exc, GeraeteFehler):
        return FeldFehler(exc.text, exc.methode, exc.argumente, exc.hresult, exc.excepinfo)
    return FeldFehler(str(exc))


def einstellungsfehler(
    fehler: Mapping[str, FeldFehler],
    *,
    gesetzt: Collection[str] = (),
    werte: Mapping[str, ParameterWert] | None = None,
) -> EinstellungsFehler:
    """Fasst Feldfehler zu einem :class:`EinstellungsFehler` zusammen (Details: erstes Feld)."""
    erster = next(iter(fehler.values()))
    return EinstellungsFehler(
        {k: f.text for k, f in fehler.items()},
        gesetzt=gesetzt,
        werte=werte,
        methode=erster.methode,
        argumente=erster.argumente,
        hresult=erster.hresult,
        excepinfo=erster.excepinfo,
    )


@dataclass
class _Lauf:
    """Zustand eines Schreib- oder Leseaufrufs (Proxys zwischenspeichern, Fehler sammeln)."""

    props: WhitelistProxy
    acq: WhitelistProxy
    auftraege: Mapping[str, Auftrag]
    cache: dict[str, object] = field(default_factory=dict)
    gesetzt: list[str] = field(default_factory=list)
    fehler: dict[str, FeldFehler] = field(default_factory=dict)

    def melde(self, schluessel: str, exc: Exception) -> None:
        self.fehler.setdefault(schluessel, feldfehler(exc))

    def melde_text(self, schluessel: str, text: str, methode: str | None = None) -> None:
        self.fehler.setdefault(schluessel, FeldFehler(text, methode))


def gruppenobjekt(props: WhitelistProxy, gruppe: str) -> WhitelistProxy:
    """Gruppenobjekt (``FftProperties``, ``AverageProperties``, ...) aus ``props``.

    Raises
    ------
    GeraeteFehler
        Wenn die Gruppe im aktiven Modus fehlt oder kein Objekt liefert.
    """
    name, has = _GRUPPEN[gruppe]
    if getattr(props, has) is not True:
        raise GeraeteFehler(
            f"Einstellungsgruppe {name} im aktiven Modus nicht vorhanden",
            methode=f"AcquisitionProperties.{has}",
        )
    obj: WhitelistProxy | None = getattr(props, name)
    if obj is None:
        raise GeraeteFehler(f"{name} nicht verfügbar", methode=f"AcquisitionProperties.{name}")
    return obj


def _nicht_leer(obj: WhitelistProxy | None, pfad: str) -> WhitelistProxy:
    if obj is None:
        raise GeraeteFehler(f"{pfad} nicht verfügbar", methode=pfad)
    return obj


class EinstellungsZugriff:
    """COM-Zuordnung der Einstellungsschlüssel (Lesen, Schreiben, Vorprüfung).

    Parameters
    ----------
    katalog : Parameterkatalog
        Alter Katalog der Adapterkonfiguration (Bereiche der vier ursprünglichen Schlüssel).
    vibrometer_weg : VibrometerWeg
        Zugriffsweg auf die Vibrometer-Einstellungen.
    filter_progids : mapping
        Katalog-Filtertyp (``"Lowpass"``, ``"Highpass"``, ``"Bandpass"``, ``"Notch"``,
        ``"None"``) → ProgID des Filterobjekts; fehlt der Typ, ist er nicht schreibbar.
    dispatch : callable
        Legt ein COM-Objekt zu einer ProgID an (nur für die freigegebenen Filter-ProgIDs).
    richtlinie, kontext
        Whitelist-Richtlinie und -Kontext des Adapters.
    validator_rueckfall_direkt : bool
        Rückfall S4: ohne Validator die FFT-Properties direkt setzen.
    max_kanaele : int
        Obergrenze der Kanalnummern (Ressourcenschranke).
    """

    def __init__(
        self,
        *,
        katalog: Parameterkatalog,
        vibrometer_weg: VibrometerWeg,
        filter_progids: Mapping[str, str],
        dispatch: Callable[[str], object],
        richtlinie: Richtlinie,
        kontext: ProxyKontext,
        validator_rueckfall_direkt: bool,
        max_kanaele: int,
    ) -> None:
        self._katalog = katalog
        self._weg = vibrometer_weg
        self._filter_progids = dict(filter_progids)
        self._dispatch = dispatch
        self._richtlinie = richtlinie
        self._kontext = kontext
        self._rueckfall = validator_rueckfall_direkt
        self._max_kanaele = max_kanaele

    # --- Vorprüfung (ohne Gerät) ---------------------------------------------------------

    def loese(self, schluessel: str, methode: str) -> tuple[EinstellungsSpec, int | None]:
        """Löst einen Schlüssel ohne Gerätezugriff auf (Kanalnummer höchstens ``max_kanaele``).

        Raises
        ------
        GeraeteFehler
            Bei unbekanntem Schlüssel ("Unbekannter Parameter"), Schlüssel nur im alten Katalog
            ("keine COM-Zuordnung") oder ungültigem Kanalschlüssel.
        """
        try:
            return EINSTELLUNGSKATALOG.loese(
                schluessel, GeraeteStufen(kanal_anzahl=self._max_kanaele)
            )
        except ValueError as exc:
            neu = str(exc)
        if isinstance(schluessel, str) and not schluessel.startswith("kanal."):
            try:
                self._katalog.spec(schluessel)
            except ValueError as alt:
                raise GeraeteFehler(str(alt), methode=methode) from None
            raise GeraeteFehler(
                f"Parameter '{schluessel}' hat keine COM-Zuordnung im Adapter", methode=methode
            )
        raise GeraeteFehler(neu, methode=methode)

    def loese_alle(
        self, schluessel: Collection[str], methode: str
    ) -> dict[str, tuple[EinstellungsSpec, int | None]]:
        """Löst alle Schlüssel auf (zum Lesen); Reihenfolge bleibt erhalten."""
        return {k: self.loese(k, methode) for k in schluessel}

    def pruefe_vorab(self, parameter: Mapping[str, object], methode: str) -> dict[str, Auftrag]:
        """Prüft Schlüssel und Werte ohne Gerätezugriff und normalisiert die Werte.

        Raises
        ------
        VerweigertFehler
            Bei Anzeigefeldern und Generatorfeldern (nie über diesen Weg schreibbar).
        GeraeteFehler
            Bei unbekanntem Schlüssel oder ungültigem Wert (Typ, Bereich, Enum).
        """
        auftraege: dict[str, Auftrag] = {}
        for schluessel, wert in parameter.items():
            spec, kanal = self.loese(schluessel, methode)
            if spec.schreibbarkeit == "nur_lesen":
                raise VerweigertFehler(
                    f"Einstellung '{schluessel}' ist nur Anzeige (nicht schreibbar)",
                    methode=methode,
                )
            if spec.schreibbarkeit == "nur_anregung":
                raise VerweigertFehler(
                    f"Einstellung '{schluessel}' ist nur im Anregungsfenster schreibbar "
                    "(Generator, noch nicht freigegeben)",
                    methode=methode,
                )
            try:
                if schluessel in self._katalog:
                    self._katalog.spec(schluessel).pruefe(wert)
                normiert = replace(spec, stufen_quelle=None).pruefe(wert)
            except ValueError as exc:
                raise GeraeteFehler(
                    str(exc), methode=methode, argumente=(schluessel, wert)
                ) from None
            auftraege[schluessel] = Auftrag(schluessel, spec, kanal, normiert)
        return auftraege

    # --- Gerätelisten --------------------------------------------------------------------

    def lies_stufen(self, props: WhitelistProxy, acq: WhitelistProxy) -> GeraeteStufen:
        """Liest die Listen und Anzahlen des Geräts; Nicht Lesbares bleibt ``None``.

        Die Listen von Linien, Messbereichen und Trackingfiltern hängen von der aktuellen
        Bandbreite ab (Stand dieses Aufrufs).
        """
        lauf = _Lauf(props, acq, {})
        bandbreiten: tuple[float, ...] | None = None
        linien: tuple[int, ...] | None = None
        try:
            validator = self._validator(gruppenobjekt(props, "fft"))
            if validator is not None:
                bandbreiten = stufen_aus_roh(
                    validator.AvailableBandwidths, "FftValidator.AvailableBandwidths"
                )
                linien = _ganzzahl_liste(validator.AvailableLines, "FftValidator.AvailableLines")
        except _FELDFEHLER as exc:
            if isinstance(exc, _DURCHREICHEN):
                raise
        messbereiche: tuple[str, ...] | None = None
        trackingfilter: tuple[str, ...] | None = None
        if self._weg is not VibrometerWeg.AUS:
            messbereiche = self._bereichsnamen_oder_none(lauf, tracking=False)
            trackingfilter = self._bereichsnamen_oder_none(lauf, tracking=True)
        try:
            kanaele: int | None = self._kanalanzahl(lauf)
        except _FELDFEHLER as exc:
            if isinstance(exc, _DURCHREICHEN):
                raise
            kanaele = None
        return GeraeteStufen(bandbreiten, linien, messbereiche, trackingfilter, kanaele)

    def _bereichsnamen_oder_none(self, lauf: _Lauf, *, tracking: bool) -> tuple[str, ...] | None:
        try:
            return self._bereichsnamen(lauf, tracking=tracking)
        except _DURCHREICHEN:
            raise
        except _FELDFEHLER:
            return None

    def _bereichsnamen(self, lauf: _Lauf, *, tracking: bool) -> tuple[str, ...]:
        """Namen der Messbereiche bzw. Trackingfilter-Bereiche aus ``Infos.Vibrometers``."""
        infos = _nicht_leer(lauf.acq.Infos, "Acquisition.Infos")
        if infos.HasVibrometers is not True:
            raise GeraeteFehler(
                "Infos.HasVibrometers ist nicht True", methode="Infos.HasVibrometers"
            )
        gruppe = _nicht_leer(infos.Vibrometers.Item(1), "Infos.Vibrometers.Item(1)")
        if tracking:
            eintrag = _nicht_leer(
                gruppe.Filters.ByKey(int(VibFilterType.TRACKING)), "ControllerGroup.Filters"
            )
        else:
            eintrag = _nicht_leer(
                gruppe.Quantities.ByKey(int(VibQuantityType.VELOCITY)),
                "ControllerGroup.Quantities",
            )
        bereiche = _nicht_leer(eintrag.Ranges, "Ranges")
        pfad = "Ranges.Count"
        anzahl = als_ganzzahl(bereiche.Count, pfad)
        if not 1 <= anzahl <= MAX_BEREICHE:
            raise GeraeteFehler(
                f"{pfad}: 1 bis {MAX_BEREICHE} erwartet, erhalten {anzahl}", methode=pfad
            )
        namen: list[str] = []
        for i in range(anzahl):  # 0-basiert wie IndexOf ([BEM], am Gerät ungeprüft)
            element = _nicht_leer(bereiche.Item(i), f"Ranges.Item({i})")
            name = element.Name
            if not isinstance(name, str) or not name:
                raise GeraeteFehler(f"Ranges.Item({i}).Name: Text erwartet", methode="Ranges")
            namen.append(name)
        return tuple(namen)

    def _validator(self, fft: WhitelistProxy) -> WhitelistProxy | None:
        """Validator-Objekt oder ``None``, wenn die Property nicht existiert.

        Raises
        ------
        GeraeteFehler
            Wenn die Property existiert, aber kein Objekt liefert.
        """
        if not fft.existiert("FftAcqPropertiesValidator"):
            return None
        validator: WhitelistProxy | None = fft.FftAcqPropertiesValidator
        if validator is None:
            raise GeraeteFehler(
                "FftAcqPropertiesValidator lieferte kein Objekt",
                methode="FftProperties.FftAcqPropertiesValidator",
            )
        return validator

    # --- Navigation ----------------------------------------------------------------------

    def _kanalanzahl(self, lauf: _Lauf) -> int:
        if "kanalanzahl" not in lauf.cache:
            if lauf.props.HasChannelsProperties is not True:
                raise GeraeteFehler(
                    "Einstellungsgruppe ChannelsProperties im aktiven Modus nicht vorhanden",
                    methode="AcquisitionProperties.HasChannelsProperties",
                )
            kanaele = _nicht_leer(
                lauf.props.ChannelsProperties, "AcquisitionProperties.ChannelsProperties"
            )
            lauf.cache["kanaele"] = kanaele
            lauf.cache["kanalanzahl"] = als_ganzzahl(kanaele.Count, "ChannelsProperties.Count")
        anzahl = lauf.cache["kanalanzahl"]
        assert isinstance(anzahl, int)
        return anzahl

    def _kanal(self, lauf: _Lauf, nr: int) -> WhitelistProxy:
        anzahl = self._kanalanzahl(lauf)
        if nr > anzahl:
            raise GeraeteFehler(
                f"Kanal {nr} existiert nicht (Gerät meldet {anzahl} Kanäle)",
                methode="ChannelsProperties.Count",
            )
        name = f"kanal.{nr}"
        if name not in lauf.cache:
            kanaele = lauf.cache["kanaele"]
            assert isinstance(kanaele, WhitelistProxy)
            lauf.cache[name] = _nicht_leer(kanaele.Item(nr), f"ChannelsProperties.Item({nr})")
        kanal = lauf.cache[name]
        assert isinstance(kanal, WhitelistProxy)
        return kanal

    def _gruppe(self, lauf: _Lauf, gruppe: str) -> WhitelistProxy:
        if gruppe not in lauf.cache:
            lauf.cache[gruppe] = gruppenobjekt(lauf.props, gruppe)
        obj = lauf.cache[gruppe]
        assert isinstance(obj, WhitelistProxy)
        return obj

    def _objekt_zu(self, lauf: _Lauf, spec: EinstellungsSpec, kanal: int | None) -> WhitelistProxy:
        if spec.com_gruppe == "kanal":
            assert kanal is not None
            return self._kanal(lauf, kanal)
        if spec.com_gruppe in _GRUPPEN:
            return self._gruppe(lauf, spec.com_gruppe)
        raise GeraeteFehler(
            f"Parameter '{spec.schluessel}' hat keine COM-Zuordnung im Adapter",
            methode="setze_parameter",
        )

    # --- Schreiben -----------------------------------------------------------------------

    def setze(
        self, props: WhitelistProxy, acq: WhitelistProxy, auftraege: Mapping[str, Auftrag]
    ) -> tuple[list[str], dict[str, FeldFehler]]:
        """Schreibt die vorgeprüften Aufträge in Abhängigkeitsreihenfolge.

        Returns
        -------
        tuple
            Erfolgreich geschriebene Schlüssel und Fehler je Schlüssel. Zurückgelesen wird
            hier **nicht** (Aufrufer: :meth:`lies`, dann Soll/Ist-Vergleich).
        """
        lauf = _Lauf(props, acq, auftraege)
        reihenfolge = EINSTELLUNGSKATALOG.schreibreihenfolge(
            auftraege, GeraeteStufen(kanal_anzahl=self._max_kanaele)
        )
        # Mittelung zuletzt (unabhängig von den übrigen; Aufruffolge der Altschlüssel, A5).
        reihenfolge.sort(key=lambda k: auftraege[k].spec.com_gruppe == "mittelung")
        erledigt: set[str] = set()
        for schluessel in reihenfolge:
            if schluessel in erledigt:
                continue
            auftrag = auftraege[schluessel]
            blockiert = self._blockiert(auftrag, lauf)
            if blockiert is not None:
                lauf.melde_text(schluessel, blockiert)
                continue
            block = self._block(auftrag, reihenfolge, auftraege)
            erledigt.update(block)
            try:
                self._schreibe(lauf, block)
            except _DURCHREICHEN:
                raise
            except _FELDFEHLER as exc:
                for k in block:
                    lauf.melde(k, exc)
        gesetzt = [k for k in reihenfolge if k in lauf.gesetzt and k not in lauf.fehler]
        return gesetzt, lauf.fehler

    @staticmethod
    def _block(
        auftrag: Auftrag, reihenfolge: list[str], auftraege: Mapping[str, Auftrag]
    ) -> list[str]:
        """Schlüssel, die zusammen geschrieben werden (FFT-Validator, Filter je Kanal)."""
        spec = auftrag.spec
        if spec.staging == "validator":
            return [k for k in reihenfolge if auftraege[k].spec.staging == "validator"]
        if spec.com_gruppe == "kanal" and spec.schluessel.rsplit(".", 1)[-1] in _FILTER_FELDER:
            return [
                k
                for k in reihenfolge
                if auftraege[k].kanal == auftrag.kanal
                and auftraege[k].spec.schluessel.rsplit(".", 1)[-1] in _FILTER_FELDER
            ]
        return [auftrag.schluessel]

    @staticmethod
    def _blockiert(auftrag: Auftrag, lauf: _Lauf) -> str | None:
        """Grund, wenn eine angeforderte Voraussetzung im selben Aufruf gescheitert ist."""
        spec = auftrag.spec
        for dep in spec.abhaengig_von:
            if dep.startswith("kanal.*."):
                vorlage = _KANAL_VORLAGE + dep[len("kanal.*.") :]
                kandidaten = [k for k, a in lauf.auftraege.items() if a.spec.schluessel == vorlage]
            elif dep.startswith(_KANAL_VORLAGE):
                kandidaten = [
                    k
                    for k, a in lauf.auftraege.items()
                    if a.spec.schluessel == dep and a.kanal == auftrag.kanal
                ]
            else:
                kandidaten = [dep] if dep in lauf.auftraege else []
            for k in kandidaten:
                if k in lauf.fehler:
                    return f"übersprungen: Voraussetzung '{k}' ist fehlgeschlagen"
        return None

    def _schreibe(self, lauf: _Lauf, block: list[str]) -> None:
        auftrag = lauf.auftraege[block[0]]
        spec = auftrag.spec
        if spec.staging == "validator":
            self._schreibe_fft(lauf, block)
        elif spec.com_gruppe == "kanal" and spec.schluessel.rsplit(".", 1)[-1] in _FILTER_FELDER:
            self._schreibe_filter(lauf, block)
        elif spec.com_gruppe == "vibrometer":
            self._schreibe_vibrometer(lauf, auftrag)
        else:
            obj = self._objekt_zu(lauf, spec, auftrag.kanal)
            assert auftrag.wert is not None
            setattr(obj, spec.com_property, katalog_zu_com(spec, auftrag.wert))
            lauf.gesetzt.append(auftrag.schluessel)

    def _schreibe_fft(self, lauf: _Lauf, keys: list[str]) -> None:
        """FFT-Felder im Validator vorbereiten und atomar übernehmen (S3, Rückfall S4).

        Reihenfolge: Bandbreite, Linien, Von, Bis, Überlappung (Bandbreite vor Linien,
        ``AvailableLines`` hängt von ihr ab). Ist Von/Bis nicht angefordert, werden mit der
        Bandbreite Von = 0 und Bis = Bandbreite gesetzt (ADR-031).
        """
        fft = self._gruppe(lauf, "fft")
        validator = self._validator(fft)
        if validator is None and not self._rueckfall:
            raise GeraeteFehler(
                "Validator fehlt (FftAcqPropertiesValidator nicht vorhanden); Rückfall S4 "
                "(validator_rueckfall_direkt) ist ausgeschaltet",
                methode="FftProperties.FftAcqPropertiesValidator",
            )
        ziel = fft if validator is None else validator
        if ziel is fft:
            # Rückfall S4: Jede Zuweisung wirkt sofort und ist nicht zurücknehmbar. Darum wird
            # vorab geprüft und bei Unzulässigem nichts geschrieben (sicherer als Wiederherstellen:
            # der Ausgangsstand ließe sich bei einem Fehler im Rückschreiben nicht garantieren).
            nicht_direkt = [k for k in keys if k != "fft.linien"]
            if nicht_direkt:
                raise GeraeteFehler(
                    "Rückfall S4 (ohne Validator): nur fft.linien ist direkt schreibbar "
                    "(Bandbreite: keine Stufenliste AvailableBandwidths ohne Validator; Von/Bis/"
                    f"Überlappung den Validator); nicht schreibbar: {', '.join(nicht_direkt)}; "
                    "nichts geschrieben",
                    methode="FftProperties.FftAcqPropertiesValidator",
                )
        self._pruefe_frequenzbereich(lauf, keys)
        vorbereitet: list[str] = []
        bandbreite_hz: float | None = None

        def versuche(schluessel: str, schritt: Callable[[], None]) -> bool:
            blockiert = self._blockiert(lauf.auftraege[schluessel], lauf)
            if blockiert is not None:
                lauf.melde_text(schluessel, blockiert)
                return False
            try:
                schritt()
            except _DURCHREICHEN:
                raise
            except _FELDFEHLER as exc:
                lauf.melde(schluessel, exc)
                return False
            vorbereitet.append(schluessel)
            return True

        def wert(schluessel: str) -> float:
            w = lauf.auftraege[schluessel].wert
            assert isinstance(w, int | float) and not isinstance(w, bool)
            return float(w)

        if "fft.bandbreite_hz" in keys:

            def setze_bandbreite() -> None:
                nonlocal bandbreite_hz
                soll = wert("fft.bandbreite_hz")
                if ziel is fft:
                    raise GeraeteFehler(
                        "Bandbreite: ohne Validator (Rückfall S4) gibt es keine Stufenliste "
                        "(AvailableBandwidths); Bandbreite wird nicht gesetzt",
                        methode="FftProperties.FftAcqPropertiesValidator",
                        argumente=(f"{soll!r}",),
                    )
                stufen = stufen_aus_roh(
                    ziel.AvailableBandwidths, "FftValidator.AvailableBandwidths"
                )
                if not ist_stufe(soll, stufen):
                    raise GeraeteFehler(
                        f"Bandbreite {stufen_text([soll])} Hz ist keine PSV-Stufe "
                        f"(Stufen: {stufen_text(stufen)} Hz)",
                        methode="FftValidator.AvailableBandwidths",
                        argumente=(f"{soll!r}",),
                    )
                ziel.Bandwidth = soll
                bandbreite_hz = soll

            versuche("fft.bandbreite_hz", setze_bandbreite)
        if "fft.linien" in keys:

            def setze_linien() -> None:
                soll = int(wert("fft.linien"))
                # Keine Listenprüfung (AvailableLines): der Validator weist Ungültiges ab, und das
                # Rücklesen deckt stilles Einrasten auf (Aufruffolge der Altschlüssel, A5).
                ziel.Lines = soll

            versuche("fft.linien", setze_linien)
        for schluessel, com_name in (
            ("fft.start_frequenz_hz", "StartFrequency"),
            ("fft.end_frequenz_hz", "EndFrequency"),
        ):
            if schluessel in keys:
                versuche(
                    schluessel,
                    functools.partial(self._setze_frequenz, ziel, fft, com_name, wert(schluessel)),
                )
        if "fft.ueberlappung_prozent" in keys:

            def setze_ueberlappung() -> None:
                if ziel is fft:
                    raise GeraeteFehler(
                        "Überlappung nur über den Validator (kein Schreibrecht im Rückfall S4)",
                        methode="FftProperties.Overlap",
                    )
                ziel.Overlap = wert("fft.ueberlappung_prozent")

            versuche("fft.ueberlappung_prozent", setze_ueberlappung)
        if bandbreite_hz is not None and "fft.bandbreite_hz" in vorbereitet:
            # Voller Bereich: Von = 0, Bis = Bandbreite (Nutzerentscheidung 2026-11-23); nur
            # was nicht angefordert ist, erst nach Bandwidth und Lines (GetMinMaxFrequencyRange,
            # I5 2.6). Die Rückprobe (Steuerung) prüft, ob PSV die Werte übernommen hat.
            try:
                if "fft.start_frequenz_hz" not in keys:
                    ziel.StartFrequency = 0.0
                if "fft.end_frequenz_hz" not in keys:
                    ziel.EndFrequency = bandbreite_hz
            except _DURCHREICHEN:
                raise
            except _FELDFEHLER as exc:
                lauf.melde("fft.bandbreite_hz", exc)
                vorbereitet.remove("fft.bandbreite_hz")
        # Atomar: scheitert irgendein Schritt, wird nichts übernommen (Validator nicht
        # committet, kein Zustand mit Bis > Bandbreite) und alle Felder des Blocks gelten als
        # gescheitert. Im Rückfall S4 (direkte Zuweisung) wirkt ein Schreibschritt sofort und
        # lässt sich nicht zurücknehmen; dort gibt es nur ``Lines``.
        gescheitert = [k for k in keys if k in lauf.fehler]
        if gescheitert:
            erster = gescheitert[0]
            for k in keys:
                if k not in lauf.fehler:
                    lauf.melde_text(
                        k,
                        f"nicht übernommen: FFT-Block atomar verworfen ('{erster}' scheiterte)",
                        lauf.fehler[erster].methode,
                    )
            return
        if ziel is not fft and vorbereitet:
            try:
                fft.FftAcqPropertiesValidator = ziel
            except _DURCHREICHEN:
                raise
            except _FELDFEHLER as exc:
                for k in keys:
                    lauf.melde(k, exc)
                return
        lauf.gesetzt.extend(vorbereitet)

    @staticmethod
    def _pruefe_frequenzbereich(lauf: _Lauf, keys: list[str]) -> None:
        """Vorab (nichts geschrieben): ``0 <= Von < Bis <= Bandbreite``, soweit angefordert.

        Der Validator von PSV prüft das ebenfalls; hier wird ein offensichtlich ungültiger
        Bereich gar nicht erst ins Staging geschrieben.
        """

        def hz(schluessel: str) -> float | None:
            if schluessel not in keys:
                return None
            w = lauf.auftraege[schluessel].wert
            return float(w) if isinstance(w, int | float) and not isinstance(w, bool) else None

        von, bis, band = (
            hz("fft.start_frequenz_hz"),
            hz("fft.end_frequenz_hz"),
            hz("fft.bandbreite_hz"),
        )
        problem: str | None = None
        if von is not None and bis is not None and not 0.0 <= von < bis:
            problem = (
                f"Frequenzbereich ungültig: Von {von:g} Hz muss in [0, Bis) liegen (Bis {bis:g} Hz)"
            )
        elif bis is not None and band is not None and bis > band * (1.0 + 1e-12):
            problem = f"Frequenzbereich ungültig: Bis {bis:g} Hz über der Bandbreite {band:g} Hz"
        elif von is not None and band is not None and von >= band:
            problem = (
                f"Frequenzbereich ungültig: Von {von:g} Hz nicht unter der Bandbreite {band:g} Hz"
            )
        if problem is not None:
            raise GeraeteFehler(problem, methode="FftValidator.StartFrequency")

    @staticmethod
    def _setze_frequenz(
        ziel: WhitelistProxy, fft: WhitelistProxy, name: str, wert_hz: float
    ) -> None:
        if ziel is fft:
            raise GeraeteFehler(
                f"{name}: nur über den Validator (kein Schreibrecht im Rückfall S4)",
                methode=f"FftProperties.{name}",
            )
        setattr(ziel, name, wert_hz)

    # --- Filter --------------------------------------------------------------------------

    def _lies_filterobjekt(
        self, filt: WhitelistProxy
    ) -> tuple[str, str | None, float | None, float | None]:
        """Typ-Name, Güte-Name und Eckfrequenzen eines Filterobjekts (``None``: nicht lesbar)."""
        try:
            typ = DigitalFilterType(als_ganzzahl(filt.Type, "DigitalFilter.Type"))
        except ValueError:
            raise GeraeteFehler(
                f"DigitalFilter.Type: unbekannter Wert {filt.Type!r}", methode="DigitalFilter.Type"
            ) from None
        guete: str | None = None
        c1: float | None = None
        c2: float | None = None
        try:
            guete = EINSTELLUNGSKATALOG.vorlage("kanal.<i>.filter_guete").enum_name(
                als_ganzzahl(filt.Quality, "DigitalFilter.Quality")
            )
        except _DURCHREICHEN:
            raise
        except _FELDFEHLER:
            pass  # nicht lesbar: bleibt None (getrennt von den Eckfrequenzen)
        try:
            if typ in BANDFILTER:
                c1 = als_float(filt.CutoffFreq1, "DigitalFilter.CutoffFreq1")
                c2 = als_float(filt.CutoffFreq2, "DigitalFilter.CutoffFreq2")
            elif typ is not DigitalFilterType.NONE:
                c1 = als_float(filt.CutoffFreq, "DigitalFilter.CutoffFreq")
        except _DURCHREICHEN:
            raise
        except _FELDFEHLER:
            pass  # nicht lesbar: bleibt None; fehlende Werte werden beim Schreiben gemeldet
        return DIGITAL_FILTER_NAMEN[typ], guete, c1, c2

    def _schreibe_filter(self, lauf: _Lauf, keys: list[str]) -> None:
        """Weist ein vollständig befülltes, neues Filterobjekt zu (BEM-Vorbild).

        Nicht angeforderte Werte stammen vom aktuellen Filter, aber nur, wenn der Filtertyp
        gleich bleibt (Güte bleibt auch beim Typwechsel). Alle Felder des Kanals fallen
        gemeinsam durch, wenn das Objekt nicht gebaut oder zugewiesen werden kann.
        """
        auftrag0 = lauf.auftraege[keys[0]]
        assert auftrag0.kanal is not None
        felder = {lauf.auftraege[k].spec.schluessel.rsplit(".", 1)[-1]: k for k in keys}
        kanal = self._kanal(lauf, auftrag0.kanal)
        aktuell = _nicht_leer(kanal.DigitalFilter, "Channel.DigitalFilter")
        ist_typ, ist_guete, ist_c1, ist_c2 = self._lies_filterobjekt(aktuell)

        def soll(feld: str) -> EinstellungsWert | None:
            k = felder.get(feld)
            return None if k is None else lauf.auftraege[k].wert

        typ_neu = soll("filter_typ")
        typ = ist_typ if typ_neu is None else typ_neu
        assert isinstance(typ, str)
        gleich = typ == ist_typ
        guete = soll("filter_guete") if "filter_guete" in felder else ist_guete
        if ist_typ == "None" and "filter_guete" not in felder:
            guete = None  # nach Typ None ist die Güte nicht anwendbar (nie still übernommen)
        c1 = soll("filter_eckfrequenz_hz") if "filter_eckfrequenz_hz" in felder else None
        c2 = soll("filter_eckfrequenz2_hz") if "filter_eckfrequenz2_hz" in felder else None
        if gleich:
            c1 = ist_c1 if c1 is None else c1
            c2 = ist_c2 if c2 is None else c2
        band = typ in ("Bandpass", "Notch")
        problem: str | None = None
        if typ == "None":
            # Typ None (auch "bleibt None", c1/c2 stammen dann aus dem Ist-Filter) ist nur ein
            # Fehler, wenn Güte oder Eckfrequenz ausdrücklich angefordert sind.
            if felder.keys() & {"filter_guete", "filter_eckfrequenz_hz", "filter_eckfrequenz2_hz"}:
                problem = "Filtertyp None hat weder Güte noch Eckfrequenz"
        elif typ != "None" and not band and "filter_eckfrequenz2_hz" in felder:
            problem = f"Zweite Eckfrequenz gibt es nur bei Bandpass/Bandsperre, nicht bei {typ}"
        elif typ != "None" and ist_typ == "None" and guete is None:
            problem = f"Güte fehlt (Wechsel von Typ None auf {typ}; Güte muss angegeben werden)"
        elif typ != "None" and c1 is None:
            problem = f"Eckfrequenz fehlt (Filtertyp {typ}; bei Typwechsel muss sie angegeben sein)"
        elif band and c2 is None:
            problem = f"Zweite Eckfrequenz fehlt (Filtertyp {typ})"
        elif band and isinstance(c1, int | float) and isinstance(c2, int | float) and c1 >= c2:
            problem = (
                f"Bandfilter {typ}: untere Eckfrequenz {c1:g} Hz muss kleiner sein als die "
                f"obere {c2:g} Hz"
            )
        elif typ != "None" and ist_typ != "None" and "filter_guete" not in felder and guete is None:
            problem = "Güte des aktuellen Filters nicht lesbar und nicht angegeben (fail-closed)"
        if problem is None and typ not in self._filter_progids:
            problem = (
                f"Für den Filtertyp {typ} ist keine ProgID konfiguriert (filter_progids; ProgID "
                "am Gerät ungeprüft, O15 V4): Filter nicht schreibbar"
            )
        if problem is not None:
            raise GeraeteFehler(problem, methode="Channel.DigitalFilter")
        neu = oeffne(self._filter_progids[typ], self._dispatch, self._richtlinie, self._kontext)
        guete_spec = EINSTELLUNGSKATALOG.vorlage("kanal.<i>.filter_guete")
        if typ != "None":
            if isinstance(guete, str):
                neu.Quality = guete_spec.com_wert(guete)
            assert isinstance(c1, int | float)
            if band:
                assert isinstance(c2, int | float)
                neu.CutoffFreq1 = float(c1)
                neu.CutoffFreq2 = float(c2)
            else:
                neu.CutoffFreq = float(c1)
        kanal.DigitalFilter = neu
        lauf.gesetzt.extend(keys)

    def _lies_filter_feld(
        self, lauf: _Lauf, auftrag: Auftrag, spec: EinstellungsSpec
    ) -> ParameterWert:
        assert auftrag.kanal is not None
        kanal = self._kanal(lauf, auftrag.kanal)
        filt = _nicht_leer(kanal.DigitalFilter, "Channel.DigitalFilter")
        feld = spec.schluessel.rsplit(".", 1)[-1]
        roh_typ = als_ganzzahl(filt.Type, "DigitalFilter.Type")
        try:
            typ = DigitalFilterType(roh_typ)
        except ValueError:
            raise GeraeteFehler(
                f"DigitalFilter.Type: unbekannter Wert {roh_typ!r}", methode="DigitalFilter.Type"
            ) from None
        if feld == "filter_typ":
            return DIGITAL_FILTER_NAMEN[typ]
        if typ is DigitalFilterType.NONE:
            raise GeraeteFehler(
                "nicht anwendbar: Filtertyp None hat weder Güte noch Eckfrequenz",
                methode="DigitalFilter.Type",
            )
        if feld == "filter_guete":
            return com_zu_katalog(spec, filt.Quality, "DigitalFilter.Quality", anzeige=False)
        if feld == "filter_eckfrequenz2_hz":
            if typ not in BANDFILTER:
                raise GeraeteFehler(
                    f"nicht anwendbar: {DIGITAL_FILTER_NAMEN[typ]} hat nur eine Eckfrequenz",
                    methode="DigitalFilter.Type",
                )
            return als_float(filt.CutoffFreq2, "DigitalFilter.CutoffFreq2")
        if typ in BANDFILTER:
            return als_float(filt.CutoffFreq1, "DigitalFilter.CutoffFreq1")
        return als_float(filt.CutoffFreq, "DigitalFilter.CutoffFreq")

    # --- Vibrometer ----------------------------------------------------------------------

    def _vib_einstellungen(self, lauf: _Lauf) -> WhitelistProxy:
        """``IControllerSettings`` über den konfigurierten Weg (Weg A, Weg B oder A dann B)."""
        if self._weg is VibrometerWeg.AUS:
            raise GeraeteFehler(
                "Vibrometer: Zugriff ist ausgeschaltet (Konfiguration vibrometer_weg=aus; "
                "Weg am Gerät ungeprüft, O15 2.8/V2); nur Anzeige in .set bzw. PSV",
                methode="vibrometer",
            )
        if "vib" in lauf.cache:
            gespeichert = lauf.cache["vib"]
            assert isinstance(gespeichert, WhitelistProxy)
            return gespeichert
        wege = (
            (VibrometerWeg.PROPERTIES, VibrometerWeg.CONTROLLER)
            if self._weg is VibrometerWeg.AUTO
            else (self._weg,)
        )
        letzter: Exception | None = None
        for weg in wege:
            try:
                settings = (
                    self._vib_weg_a(lauf)
                    if weg is VibrometerWeg.PROPERTIES
                    else self._vib_weg_b(lauf)
                )
            except _DURCHREICHEN:
                raise
            except _FELDFEHLER as exc:
                letzter = exc
                continue
            lauf.cache["vib"] = settings
            return settings
        assert letzter is not None
        text = feldfehler(letzter).text
        raise GeraeteFehler(
            f"Vibrometer-Einstellungen nicht erreichbar ({self._weg.value}): {text}",
            methode="vibrometer",
        )

    @staticmethod
    def _vib_weg_a(lauf: _Lauf) -> WhitelistProxy:
        if lauf.props.HasVibrometersProperties is not True:
            raise GeraeteFehler(
                "AcquisitionProperties.HasVibrometersProperties ist nicht True",
                methode="AcquisitionProperties.HasVibrometersProperties",
            )
        vp = _nicht_leer(
            lauf.props.VibrometersProperties, "AcquisitionProperties.VibrometersProperties"
        )
        eintrag = _nicht_leer(vp.Item(1), "VibrometersProperties.Item(1)")
        return _nicht_leer(eintrag.VibControllerSettings, "VibControllerSettings")

    @staticmethod
    def _vib_weg_b(lauf: _Lauf) -> WhitelistProxy:
        infos = _nicht_leer(lauf.acq.Infos, "Acquisition.Infos")
        if infos.HasVibrometers is not True:
            raise GeraeteFehler(
                "Infos.HasVibrometers ist nicht True", methode="Infos.HasVibrometers"
            )
        gruppe = _nicht_leer(infos.Vibrometers.Item(1), "Infos.Vibrometers.Item(1)")
        regler = _nicht_leer(gruppe.Controllers.Item(0), "ControllerGroup.Controllers.Item(0)")
        return _nicht_leer(regler.Settings, "Controller.Settings")

    def _vib_objekt(self, lauf: _Lauf, schluessel: str) -> WhitelistProxy:
        """``QuantitySettings`` bzw. ``FilterSettings`` zum Schlüssel (``ByKey``)."""
        settings = self._vib_einstellungen(lauf)
        if schluessel in _VIB_FILTERSCHLUESSEL:
            sammlung = _nicht_leer(settings.FilterSettingsCollection, "FilterSettingsCollection")
            return _nicht_leer(
                sammlung.ByKey(int(_VIB_FILTERSCHLUESSEL[schluessel])),
                "FilterSettingsCollection.ByKey",
            )
        sammlung = _nicht_leer(settings.QuantitySettingsCollection, "QuantitySettingsCollection")
        return _nicht_leer(
            sammlung.ByKey(int(VibQuantityType.VELOCITY)), "QuantitySettingsCollection.ByKey"
        )

    def _schreibe_vibrometer(self, lauf: _Lauf, auftrag: Auftrag) -> None:
        """Messbereich bzw. Trackingfilter setzen (Name muss vom Gerät gemeldet sein)."""
        spec = auftrag.spec
        soll_name = auftrag.wert
        assert isinstance(soll_name, str)
        tracking = spec.schluessel == "vibrometer.trackingfilter"
        namen = self._bereichsnamen(lauf, tracking=tracking)
        geraet = (
            GeraeteStufen(trackingfilter=namen) if tracking else GeraeteStufen(messbereiche=namen)
        )
        try:
            spec.pruefe(soll_name, geraet)
        except ValueError as exc:
            raise GeraeteFehler(
                str(exc), methode="Infos.Vibrometers", argumente=(repr(soll_name),)
            ) from None
        ziel = self._vib_objekt(lauf, spec.schluessel)
        ziel.Range = soll_name
        lauf.gesetzt.append(auftrag.schluessel)

    def _lies_vibrometer_feld(self, lauf: _Lauf, spec: EinstellungsSpec) -> ParameterWert:
        schluessel = spec.schluessel
        if schluessel == "vibrometer.clear_modus":
            roh = self._vib_einstellungen(lauf).DecoderClearMode
            return com_zu_katalog(spec, roh, "ControllerSettings.DecoderClearMode", anzeige=True)
        ziel = self._vib_objekt(lauf, schluessel)
        name = "Range" if schluessel in _VIB_FILTERSCHLUESSEL else _VIB_QUANTITAET[schluessel]
        roh = getattr(ziel, name)
        return com_zu_katalog(spec, roh, f"Vibrometer.{name}", anzeige=True)

    # --- Lesen ---------------------------------------------------------------------------

    def lies(
        self,
        props: WhitelistProxy,
        acq: WhitelistProxy,
        ziele: Mapping[str, tuple[EinstellungsSpec, int | None]],
    ) -> tuple[dict[str, ParameterWert], dict[str, FeldFehler]]:
        """Liest die Felder; Fehler je Feld, die übrigen werden trotzdem gelesen."""
        auftraege = {k: Auftrag(k, s, kanal) for k, (s, kanal) in ziele.items()}
        lauf = _Lauf(props, acq, auftraege)
        werte: dict[str, ParameterWert] = {}
        for schluessel, auftrag in auftraege.items():
            try:
                werte[schluessel] = self._lies_feld(lauf, auftrag)
            except _DURCHREICHEN:
                raise
            except _FELDFEHLER as exc:
                lauf.melde(schluessel, exc)
        return werte, lauf.fehler

    def _lies_feld(self, lauf: _Lauf, auftrag: Auftrag) -> ParameterWert:
        spec = auftrag.spec
        pfad = f"{spec.com_gruppe}.{spec.com_property}"
        if not spec.com_property:
            raise GeraeteFehler(
                f"keine COM-Property bekannt (nur manuelle Angabe): {spec.beschreibung}",
                methode=pfad,
            )
        if spec.com_gruppe == "generator":
            raise GeraeteFehler(
                "Generatorfelder sind hier weder lesbar noch schreibbar (Anregungsfenster, M8)",
                methode=pfad,
            )
        if spec.schluessel == "allgemein.modus":
            return com_zu_katalog(spec, lauf.acq.Mode, "Acquisition.Mode", anzeige=False)
        if spec.com_gruppe == "vibrometer":
            return self._lies_vibrometer_feld(lauf, spec)
        if spec.com_gruppe == "hardware":
            infos = _nicht_leer(lauf.acq.Infos, "Acquisition.Infos")
            if infos.HasHardware is not True:
                raise GeraeteFehler("Infos.Hardware nicht verfügbar", methode="Infos.HasHardware")
            hardware = _nicht_leer(infos.Hardware, "Infos.Hardware")
            return com_zu_katalog(spec, hardware.TedsSensors, "Hardware.TedsSensors", anzeige=True)
        if spec.com_gruppe == "kanal" and spec.schluessel.rsplit(".", 1)[-1] in _FILTER_FELDER:
            return self._lies_filter_feld(lauf, auftrag, spec)
        obj = self._objekt_zu(lauf, spec, auftrag.kanal)
        roh = getattr(obj, spec.com_property)
        return com_zu_katalog(spec, roh, pfad, anzeige=spec.ist_anzeige and spec.typ == "text")
