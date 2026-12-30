"""Einstellungskatalog der neun PSV-Reiter (R-090, PL-090 M1, Modus FFT).

Der Katalog ist rein datengetrieben und kennt weder COM noch Oberfläche: Je Eintrag stehen
Reiter, COM-Gruppe und -Property, Werttyp, Einheit, Schreibbarkeit, Staging und
Abhängigkeiten. Adapter (M2), Ablauf (M4) und Oberfläche (M6) lesen dieselbe Tabelle.

Grundlage ist der Bericht O15 (``in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md``,
Abschnitt 2): "schreibbar" heißt dort "rw laut Polytec-Basic-Engine-Manual", am Gerät
bestätigt sind nur Bandbreite, Linien, Von, Bis und Mittelung. Die Enum-Namen und -Werte
stammen aus den PTC-Aufzählungen des Handbuchs (PTCWindowFunction, PTCTriggerSource, ...).

Schlüssel
---------
``gruppe.feld`` (z. B. ``fft.bandbreite_hz``) und ``kanal.<i>.<feld>`` (``i`` 1-basiert wie
``ChannelsProperties.Item``). Die vier Schlüssel des ursprünglichen
:data:`~ldv_automation.domaene.parameter.KATALOG` (``fft.bandbreite_hz``, ``fft.linien``,
``mittelung.anzahl``, ``mittelung.typ``) tragen ihre Grenzen aus diesem Katalog; ihr
Verhalten bleibt unverändert.

Schreibbarkeit
--------------
``schreibbar``: über COM setzbar. ``nur_lesen`` (Anzeige): Wert wird gelesen und
protokolliert, nie geschrieben. ``nur_anregung``: Generator-Felder; sie sind hier nur
markiert, die Schreiblogik (Anregungsfenster) folgt in M8. Konvention: Kein Schreibrecht
ohne zugehöriges Leserecht (``lesbar``); das erzwingt schon der Konstruktor.

Gerätelisten
------------
Stufen (Bandbreite, Linien, Vibrometerbereiche) kommen vom Gerät
(:class:`GeraeteStufen`), nie aus dem Katalog. Fehlt die Liste, wird abgelehnt.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Literal, TypeAlias, cast

from ldv_automation.domaene.parameter import KATALOG, ParameterSpec, ist_stufe, stufen_text

Reiter: TypeAlias = Literal[
    "Allgemein",
    "Kanäle",
    "Filter",
    "Frequenz",
    "Fenster",
    "Trigger",
    "SE",
    "Vibrometer",
    "Generator",
]
Werttyp: TypeAlias = Literal["bool", "enum", "int", "float", "text", "float_liste"]
Schreibbarkeit: TypeAlias = Literal["schreibbar", "nur_lesen", "nur_anregung"]
Staging: TypeAlias = Literal["direkt", "validator", "objekt", "kein"]
"""Schreibweg: ``direkt`` Property setzen, ``validator`` über den FFT-Validator (atomar),
``objekt`` neues COM-Objekt zuweisen (Digitalfilter, Signalform), ``kein`` nicht schreibbar."""

EinstellungsWert: TypeAlias = bool | int | float | str | tuple[float, ...]

REIHENFOLGE_REITER: tuple[Reiter, ...] = (
    "Allgemein",
    "Kanäle",
    "Filter",
    "Frequenz",
    "Fenster",
    "Trigger",
    "SE",
    "Vibrometer",
    "Generator",
)

_KANAL_PRAEFIX = "kanal.<i>."
_KANAL_MUSTER = re.compile(r"kanal\.([1-9][0-9]*)\.([a-z0-9_]+)")


@dataclass(frozen=True)
class EnumWert:
    """Ein Enum-Eintrag: Name (Schnittstelle der Software) und COM-Wert."""

    name: str
    com_wert: int


@dataclass(frozen=True)
class GeraeteStufen:
    """Vom Gerät gemeldete Listen und Anzahlen; ``None`` heißt "nicht gelesen".

    Parameters
    ----------
    bandbreiten_hz : tuple of float or None
        ``AvailableBandwidths`` in Hz.
    linien : tuple of int or None
        ``AvailableLines``.
    messbereiche : tuple of str or None
        Namen der Vibrometer-Messbereiche (``QuantitySettings.Range``).
    trackingfilter : tuple of str or None
        Namen der Trackingfilter-Bereiche (``FilterSettings.Range``).
    kanal_anzahl : int or None
        Anzahl der Erfassungskanäle (``ChannelsProperties.Count``).
    """

    bandbreiten_hz: tuple[float, ...] | None = None
    linien: tuple[int, ...] | None = None
    messbereiche: tuple[str, ...] | None = None
    trackingfilter: tuple[str, ...] | None = None
    kanal_anzahl: int | None = None


@dataclass(frozen=True, kw_only=True)
class EinstellungsSpec:
    """Beschreibung einer Einstellung (ein Feld eines Reiters).

    Parameters
    ----------
    schluessel : str
        Katalogschlüssel; Kanalfelder als Vorlage ``kanal.<i>.<feld>``.
    reiter : str
        Reiter der PSV-Oberfläche (O15 Abschnitt 2).
    com_gruppe, com_property : str
        COM-Zuordnung (Gruppe wie ``ParameterSpec.com_gruppe``). ``com_property`` ist leer,
        wenn O15 keine Property gefunden hat (nur manuelle Angabe im Protokoll).
    typ : str
        ``bool``, ``enum``, ``int``, ``float``, ``text`` oder ``float_liste``.
    einheit : str
        Einheit (SI bzw. wie am COM-Rand), leer wenn einheitenlos.
    schreibbarkeit : str
        ``schreibbar``, ``nur_lesen`` (Anzeige) oder ``nur_anregung``.
    lesbar : bool
        Leserecht (Rücklesen). Pflicht für jeden nicht ``nur_lesen``-Eintrag.
    staging : str
        Schreibweg (siehe :data:`Staging`).
    abhaengig_von : tuple of str
        Schlüssel (Vorlagen), die vor diesem Eintrag gesetzt werden müssen. ``kanal.<i>.x``
        meint denselben Kanal, ``kanal.*.x`` jeden Kanal.
    werte : tuple of EnumWert
        Enum-Einträge (nur ``typ == "enum"``).
    minimum, maximum : float or None
        Numerische Grenzen der Software (Geräte-Grenzen kommen aus ``stufen_quelle``).
    minimum_exklusiv : bool
        ``minimum`` selbst unzulässig.
    max_laenge : int or None
        Längenbegrenzung für ``text``.
    nicht_null : bool
        Zahl 0 ist unzulässig (z. B. Kalibrierfaktor).
    stufen_quelle : str or None
        Name eines Feldes von :class:`GeraeteStufen`; nur dort gemeldete Werte sind zulässig.
    quelle : str
        Beleg (Abschnitt in O15).
    beschreibung : str
        Kurztext für Oberfläche und Protokoll.
    """

    schluessel: str
    reiter: Reiter
    com_gruppe: str
    com_property: str
    typ: Werttyp
    einheit: str = ""
    schreibbarkeit: Schreibbarkeit = "schreibbar"
    lesbar: bool = True
    staging: Staging = "direkt"
    abhaengig_von: tuple[str, ...] = ()
    werte: tuple[EnumWert, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    minimum_exklusiv: bool = False
    max_laenge: int | None = None
    nicht_null: bool = False
    stufen_quelle: str | None = None
    quelle: str = ""
    beschreibung: str = ""

    def __post_init__(self) -> None:
        if self.schreibbarkeit != "nur_lesen" and not self.lesbar:
            raise ValueError(
                f"Einstellung '{self.schluessel}': Schreibrecht ohne Leserecht ist nicht zulässig"
            )
        if (self.schreibbarkeit == "nur_lesen") != (self.staging == "kein"):
            raise ValueError(
                f"Einstellung '{self.schluessel}': Staging 'kein' genau bei 'nur_lesen'"
            )
        if self.typ == "enum" and not self.werte:
            raise ValueError(f"Einstellung '{self.schluessel}': Enum ohne Werte")
        if self.typ != "enum" and self.werte:
            raise ValueError(f"Einstellung '{self.schluessel}': Werte nur bei Enum")

    @property
    def kanalbezogen(self) -> bool:
        """``True`` bei Kanalfeldern (``kanal.<i>.<feld>``)."""
        return self.schluessel.startswith(_KANAL_PRAEFIX)

    @property
    def ist_anzeige(self) -> bool:
        """``True`` für Anzeigefelder (nur lesen)."""
        return self.schreibbarkeit == "nur_lesen"

    def schluessel_fuer(self, kanal: int | None = None) -> str:
        """Konkreter Schlüssel; bei Kanalfeldern mit 1-basiertem Kanalindex.

        Raises
        ------
        ValueError
            Wenn ein Kanalindex fehlt, unzulässig (< 1) oder bei einem Nicht-Kanalfeld gegeben ist.
        """
        if not self.kanalbezogen:
            if kanal is not None:
                raise ValueError(f"Einstellung '{self.schluessel}' ist nicht kanalbezogen")
            return self.schluessel
        if isinstance(kanal, bool) or not isinstance(kanal, int) or kanal < 1:
            raise ValueError(f"Kanalindex muss eine Ganzzahl >= 1 sein, erhalten {kanal!r}")
        return self.schluessel.replace("<i>", str(kanal), 1)

    def _zahlenspec(self) -> ParameterSpec:
        """Zahlenprüfung der Domäne wiederverwenden (``int``/``float``)."""
        typ: Literal["int", "float"] = "int" if self.typ == "int" else "float"
        return ParameterSpec(
            schluessel=self.schluessel,
            typ=typ,
            einheit=self.einheit,
            com_gruppe=self.com_gruppe,
            minimum=self.minimum,
            maximum=self.maximum,
            minimum_exklusiv=self.minimum_exklusiv,
        )

    def pruefe(self, wert: object, geraet: GeraeteStufen | None = None) -> EinstellungsWert:
        """Prüft einen Wert gegen Typ, Bereich, Enum und Stufenliste des Geräts.

        Parameters
        ----------
        wert : object
            Zu prüfender Wert. ``bool`` ist nur für ``typ == "bool"`` zulässig; Enums nur als
            Name; Zahlen müssen endlich sein.
        geraet : GeraeteStufen or None
            Stufenlisten des Geräts; nötig, wenn ``stufen_quelle`` gesetzt ist.

        Returns
        -------
        bool, int, float, str or tuple of float
            Normalisierter Wert.

        Raises
        ------
        ValueError
            Bei falschem Typ, NaN/Inf, falschem Enum-Namen, Wert außerhalb des Bereichs oder
            der Stufen, oder wenn die nötige Stufenliste nicht vorliegt (fail-closed).
        """
        s = self.schluessel
        if self.typ == "bool":
            if not isinstance(wert, bool):
                raise ValueError(
                    f"Einstellung '{s}': bool erwartet, erhalten {type(wert).__name__}"
                )
            return wert
        if self.typ == "enum":
            namen = tuple(w.name for w in self.werte)
            if not isinstance(wert, str) or wert not in namen:
                raise ValueError(
                    f"Einstellung '{s}': Wert {wert!r} nicht in {{{', '.join(namen)}}}"
                )
            return wert
        if self.typ == "text":
            if not isinstance(wert, str):
                raise ValueError(
                    f"Einstellung '{s}': Text erwartet, erhalten {type(wert).__name__}"
                )
            if not wert.strip() or (self.max_laenge is not None and len(wert) > self.max_laenge):
                raise ValueError(
                    f"Einstellung '{s}': Länge {len(wert)} außerhalb 1 … {self.max_laenge or '∞'}"
                )
            self._pruefe_stufe_text(wert, geraet)
            return wert
        if self.typ == "float_liste":
            if not isinstance(wert, tuple | list) or not all(
                isinstance(x, int | float) and not isinstance(x, bool) and math.isfinite(x)
                for x in wert
            ):
                raise ValueError(f"Einstellung '{s}': Liste endlicher Zahlen erwartet")
            return tuple(float(x) for x in wert)
        zahl = cast(float, self._zahlenspec().pruefe(wert))  # int oder float
        if self.nicht_null and zahl == 0:
            raise ValueError(f"Einstellung '{s}': Wert 0 ist unzulässig")
        self._pruefe_stufe_zahl(zahl, geraet)
        return zahl

    def _stufen(self, geraet: GeraeteStufen | None) -> tuple[float | str, ...] | None:
        if self.stufen_quelle is None:
            return None
        stufen = None if geraet is None else getattr(geraet, self.stufen_quelle)
        if stufen is None:
            raise ValueError(
                f"Einstellung '{self.schluessel}': Stufenliste '{self.stufen_quelle}' "
                "vom Gerät nicht bekannt"
            )
        return cast(tuple[float | str, ...], tuple(stufen))

    def _pruefe_stufe_zahl(self, zahl: float, geraet: GeraeteStufen | None) -> None:
        stufen = self._stufen(geraet)
        if stufen is None:
            return
        ok = zahl in stufen if self.typ == "int" else ist_stufe(zahl, (float(x) for x in stufen))
        if not ok:
            raise ValueError(
                f"Einstellung '{self.schluessel}': Wert {stufen_text([zahl])} ist keine vom "
                f"Gerät gemeldete Stufe ({stufen_text(float(x) for x in stufen)})"
            )

    def _pruefe_stufe_text(self, wert: str, geraet: GeraeteStufen | None) -> None:
        stufen = self._stufen(geraet)
        if stufen is not None and wert not in stufen:
            raise ValueError(
                f"Einstellung '{self.schluessel}': {wert!r} ist keine vom Gerät gemeldete Stufe "
                f"({', '.join(map(str, stufen))})"
            )

    def stimmt_ueberein(self, soll: object, ist: object) -> bool:
        """Soll/Ist-Vergleich beim Zurücklesen; wirft nie, falscher Typ ist ``False``.

        Zahlen: Ganzzahl exakt, Gleitkomma ``isclose(rel_tol=1e-9, abs_tol=0)``
        (Begründung siehe ``parameter.REL_TOL_ZURUECKLESEN``). Bool, Enum-Name und Text
        exakt, Listen elementweise wie Gleitkomma.
        """
        if self.typ == "bool":
            return isinstance(soll, bool) and isinstance(ist, bool) and soll == ist
        if self.typ in ("enum", "text"):
            return isinstance(soll, str) and isinstance(ist, str) and soll == ist
        if self.typ == "float_liste":
            if not isinstance(soll, tuple | list) or not isinstance(ist, tuple | list):
                return False
            if len(soll) != len(ist):
                return False
            return all(
                self._zahlenspec_float().stimmt_ueberein(a, b)
                for a, b in zip(soll, ist, strict=True)
            )
        return self._zahlenspec().stimmt_ueberein(soll, ist)

    def _zahlenspec_float(self) -> ParameterSpec:
        return ParameterSpec(
            schluessel=self.schluessel,
            typ="float",
            einheit=self.einheit,
            com_gruppe=self.com_gruppe,
        )

    def com_wert(self, name: str) -> int:
        """COM-Wert zu einem Enum-Namen (Umrechnung an der COM-Grenze, M2).

        Raises
        ------
        ValueError
            Bei Nicht-Enum oder unbekanntem Namen.
        """
        for w in self.werte:
            if w.name == name:
                return w.com_wert
        raise ValueError(f"Einstellung '{self.schluessel}': kein Enum-Name {name!r}")

    def enum_name(self, com_wert: int) -> str | None:
        """Enum-Name zu einem gelesenen COM-Wert; ``None`` bei unbekanntem Wert."""
        for w in self.werte:
            if w.com_wert == com_wert:
                return w.name
        return None


class Einstellungskatalog:
    """Katalog der Einstellungen mit Auflösung von Kanalschlüsseln und Schreibreihenfolge.

    Parameters
    ----------
    specs : iterable of EinstellungsSpec
        Einträge in der Reihenfolge, die zugleich die Standard-Schreibreihenfolge ist.

    Raises
    ------
    ValueError
        Bei doppeltem Schlüssel oder Abhängigkeit auf einen unbekannten Schlüssel.
    """

    def __init__(self, specs: Iterable[EinstellungsSpec]) -> None:
        self._specs: dict[str, EinstellungsSpec] = {}
        for spec in specs:
            if spec.schluessel in self._specs:
                raise ValueError(f"Einstellung '{spec.schluessel}' ist doppelt im Katalog")
            self._specs[spec.schluessel] = spec
        for spec in self._specs.values():
            for dep in spec.abhaengig_von:
                if dep.replace("kanal.*.", _KANAL_PRAEFIX) not in self._specs:
                    raise ValueError(
                        f"Einstellung '{spec.schluessel}': Abhängigkeit '{dep}' unbekannt"
                    )

    def __iter__(self) -> Iterator[EinstellungsSpec]:
        return iter(tuple(self._specs.values()))

    def __len__(self) -> int:
        return len(self._specs)

    def eintraege(self, reiter: Reiter | None = None) -> tuple[EinstellungsSpec, ...]:
        """Alle Einträge, optional nur eines Reiters (Katalogreihenfolge)."""
        return tuple(s for s in self._specs.values() if reiter is None or s.reiter == reiter)

    def vorlage(self, schluessel: str) -> EinstellungsSpec:
        """Eintrag zur Katalog-Vorlage (``kanal.<i>.<feld>`` wörtlich).

        Raises
        ------
        ValueError
            Bei unbekanntem Schlüssel.
        """
        try:
            return self._specs[schluessel]
        except (KeyError, TypeError):
            raise ValueError(f"Unbekannte Einstellung '{schluessel}'") from None

    def loese(
        self, schluessel: str, geraet: GeraeteStufen | None = None
    ) -> tuple[EinstellungsSpec, int | None]:
        """Löst einen konkreten Schlüssel auf (Kanalschlüssel ``kanal.<i>.<feld>``, i >= 1).

        Returns
        -------
        tuple
            Eintrag und Kanalindex (``None`` bei Nicht-Kanalfeldern).

        Raises
        ------
        ValueError
            Bei unbekanntem Schlüssel, Kanalfeld ohne Index (auch die Vorlage
            ``kanal.<i>.x``), Index 0/negativ/führende Null, Index über ``geraet.kanal_anzahl``
            oder unbekannter Kanalanzahl (fail-closed).
        """
        if not isinstance(schluessel, str):
            raise ValueError(f"Einstellungsschlüssel muss Text sein, erhalten {schluessel!r}")
        treffer = _KANAL_MUSTER.fullmatch(schluessel)
        if treffer is None:
            spec = self.vorlage(schluessel)
            if spec.kanalbezogen:
                raise ValueError(
                    f"Einstellung '{schluessel}': Kanalfeld braucht einen Kanalindex >= 1 "
                    "(kanal.<n>.<feld>)"
                )
            return spec, None
        kanal = int(treffer.group(1))
        spec = self.vorlage(f"{_KANAL_PRAEFIX}{treffer.group(2)}")
        if geraet is None or geraet.kanal_anzahl is None:
            raise ValueError(f"Einstellung '{schluessel}': Kanalanzahl vom Gerät nicht bekannt")
        if kanal > geraet.kanal_anzahl:
            raise ValueError(
                f"Einstellung '{schluessel}': Kanal {kanal} existiert nicht "
                f"(Gerät meldet {geraet.kanal_anzahl} Kanäle)"
            )
        return spec, kanal

    def pruefe(
        self, einstellungen: Mapping[str, object], geraet: GeraeteStufen | None = None
    ) -> dict[str, EinstellungsWert]:
        """Prüft Sollwerte zum Schreiben und normalisiert sie.

        Nur ``schreibbar`` ist zulässig: Anzeigefelder und Generator-Felder (``nur_anregung``,
        Schreiblogik erst M8) werden abgelehnt.

        Raises
        ------
        ValueError
            Bei Nicht-Zuordnung, unbekanntem oder nicht schreibbarem Schlüssel oder
            ungültigem Wert. Die leere Zuordnung ist zulässig (Ergebnis leer).
        """
        if not isinstance(einstellungen, Mapping):
            raise ValueError(
                f"Einstellungen müssen eine Zuordnung sein, erhalten {type(einstellungen).__name__}"
            )
        ergebnis: dict[str, EinstellungsWert] = {}
        for schluessel, wert in einstellungen.items():
            spec, _ = self.loese(schluessel, geraet)
            if spec.schreibbarkeit == "nur_lesen":
                raise ValueError(f"Einstellung '{schluessel}' ist nur Anzeige (nicht schreibbar)")
            if spec.schreibbarkeit == "nur_anregung":
                raise ValueError(
                    f"Einstellung '{schluessel}' ist nur im Anregungsfenster schreibbar"
                )
            ergebnis[schluessel] = spec.pruefe(wert, geraet)
        return ergebnis

    def schreibreihenfolge(
        self, schluessel: Iterable[str], geraet: GeraeteStufen | None = None
    ) -> list[str]:
        """Bringt Schlüssel in eine zulässige Schreibreihenfolge.

        Abhängigkeiten (``abhaengig_von``) gelten nur zwischen angeforderten Schlüsseln;
        sonst gilt die Katalogreihenfolge, bei Kanälen aufsteigend nach Kanalindex. Die
        Sortierung ist stabil und deterministisch.

        Raises
        ------
        ValueError
            Bei unbekanntem Schlüssel, Kanalschlüssel ohne gültigen Index oder bei unbekannter
            Kanalanzahl (``geraet``), doppeltem Schlüssel oder Abhängigkeitszyklus.
        """
        angefordert = list(schluessel)
        if len(set(angefordert)) != len(angefordert):
            raise ValueError("Doppelte Schlüssel in der Anforderung")
        katalogpos = {k: i for i, k in enumerate(self._specs)}
        aufgeloest = {k: self.loese(k, geraet) for k in angefordert}
        angefordert.sort(key=lambda k: (katalogpos[self._vorlage_von(k)], aufgeloest[k][1] or 0))
        vorher: dict[str, set[str]] = {k: set() for k in angefordert}
        for k in angefordert:
            spec, kanal = aufgeloest[k]
            for dep in spec.abhaengig_von:
                if dep.startswith("kanal.*."):
                    feld = dep[len("kanal.*.") :]
                    vorher[k] |= {
                        x for x in angefordert if aufgeloest[x][1] and x.endswith("." + feld)
                    }
                elif dep.startswith(_KANAL_PRAEFIX) and kanal is not None:
                    vorher[k] |= {dep.replace("<i>", str(kanal))} & set(angefordert)
                else:
                    vorher[k] |= {dep} & set(angefordert)
            vorher[k].discard(k)
        ordnung: list[str] = []
        offen = list(angefordert)
        while offen:
            bereit = next((k for k in offen if vorher[k] <= set(ordnung)), None)
            if bereit is None:
                raise ValueError(f"Abhängigkeitszyklus zwischen {', '.join(offen)}")
            ordnung.append(bereit)
            offen.remove(bereit)
        return ordnung

    def _vorlage_von(self, schluessel: str) -> str:
        treffer = _KANAL_MUSTER.fullmatch(schluessel)
        return schluessel if treffer is None else f"{_KANAL_PRAEFIX}{treffer.group(2)}"


# --- Katalogdaten -------------------------------------------------------------------------

_O15 = "O15 "


def _enum(*paare: tuple[str, int]) -> tuple[EnumWert, ...]:
    return tuple(EnumWert(n, v) for n, v in paare)


_MODUS = _enum(
    ("Time", 0), ("Fft", 1), ("ZoomFft", 2), ("MultiFrame", 3), ("FastScan", 4),
    ("OrderTracking", 5), ("IQ", 6), ("Inplane", 7),
)  # fmt: skip
_MITTELUNG = _enum(("Off", 0), ("Magnitude", 1), ("Complex", 2), ("Time", 3), ("Peakhold", 4))
_RICHTUNG = _enum(
    ("ZPos", 0), ("ZNeg", 1), ("XPos", 2), ("XNeg", 3), ("YPos", 4), ("YNeg", 5), ("Vector3D", 6)
)
_KOPPLUNG = _enum(("AC", 0), ("DC", 1), ("Unknown", 2))
_GROESSE = _enum(
    ("Acceleration", 0), ("Angle", 1), ("AngularAcceleration", 2), ("AngularVelocity", 3),
    ("Displacement", 4), ("ElectricalCurrent", 5), ("Force", 6), ("Power", 7), ("Pressure", 8),
    ("Revolution", 9), ("RPM", 10), ("SoundPressure", 11), ("Torque", 12), ("Velocity", 13),
    ("Voltage", 14), ("Counts", 15), ("Volume", 16), ("VolumeVelocity", 17),
    ("VolumeAcceleration", 18), ("Strain", 19), ("GravitationalAcceleration", 20),
    ("Stress", 21), ("Time", 22), ("Frequency", 23), ("AngleDegree", 24),
    ("AngularAccelerationDegree", 25), ("AngularVelocityDegree", 26),
)  # fmt: skip
_FENSTER = _enum(
    ("Rectangle", 0), ("Bartlett", 1), ("BlackmanHarris", 2), ("Exponential", 3), ("FlatTop", 4),
    ("Force", 5), ("Hamming", 6), ("Hanning", 7), ("TaperedHanning", 8),
)  # fmt: skip
_FILTERTYP = _enum(("None", 0), ("Lowpass", 1), ("Highpass", 2), ("Bandpass", 3), ("Notch", 4))
"""Filtertyp: Werte sind Softwarekennungen (kein COM-Aufzählungstyp; das Objekt wird erzeugt,
ProgID offen bis M0/V4), daher nur zur Unterscheidung nummeriert."""
_GUETE = _enum(
    ("VeryLow", 0), ("Low", 1), ("Middle", 2), ("High", 3), ("VeryHigh", 4),
    ("VeryHigh200", 5), ("VeryHigh300", 6), ("VeryHigh400", 7), ("VeryHigh500", 8),
)  # fmt: skip
_TRIGGERQUELLE = _enum(("Off", 0), ("External", 1), ("Analog", 2), ("Internal", 3))
_FLANKE = _enum(("Rising", 0), ("Falling", 1))
_SE_MODUS = _enum(
    ("Fast", 0), ("FastStandard", 1), ("Standard", 2), ("StandardBest", 3), ("Best", 4)
)
_SIGNALFORM = _enum(
    ("Sine", 0), ("Square", 1), ("Triangle", 2), ("Ramp", 3), ("Sweep", 4), ("BurstChirp", 5),
    ("BurstRandom", 6), ("PeriodicChirp", 7), ("PseudoRandom", 8), ("WhiteNoise", 9),
    ("UserDefined", 10), ("Pulse", 11), ("MultiCarrierCW", 12), ("SteppedSineSweep", 13),
)  # fmt: skip


def _spec(
    schluessel: str, reiter: Reiter, gruppe: str, prop: str, typ: Werttyp, **kw: Any
) -> EinstellungsSpec:
    """Kurzform; Anzeigefelder (``nur_lesen``) bekommen automatisch Staging ``kein``."""
    if kw.get("schreibbarkeit") == "nur_lesen":
        kw.setdefault("staging", "kein")
    return EinstellungsSpec(
        schluessel=schluessel, reiter=reiter, com_gruppe=gruppe, com_property=prop, typ=typ,
        **kw,
    )  # fmt: skip


def _anzeige(
    schluessel: str, reiter: Reiter, gruppe: str, prop: str, typ: Werttyp, **kw: Any
) -> EinstellungsSpec:
    """Anzeigefeld (nur lesen); ``prop`` leer = kein COM-Weg gefunden (``lesbar=False``)."""
    kw.setdefault("lesbar", bool(prop))
    return _spec(schluessel, reiter, gruppe, prop, typ, schreibbarkeit="nur_lesen", **kw)


def _generator(schluessel: str, prop: str, typ: Werttyp, **kw: Any) -> EinstellungsSpec:
    """Generator-Feld: nur im Anregungsfenster schreibbar (Schreiblogik erst M8)."""
    return _spec(
        schluessel, "Generator", "generator", prop, typ, schreibbarkeit="nur_anregung", **kw
    )


def _bestehend(schluessel: str, reiter: Reiter, prop: str, **kw: Any) -> EinstellungsSpec:
    """Eintrag zu einem der vier ursprünglichen Schlüssel; Grenzen kommen aus ``KATALOG``."""
    alt = KATALOG.spec(schluessel)
    grenzen: dict[str, Any] = {}
    if alt.typ != "str":
        grenzen = {
            "minimum": alt.minimum,
            "maximum": alt.maximum,
            "minimum_exklusiv": alt.minimum_exklusiv,
        }
    return _spec(
        schluessel, reiter, alt.com_gruppe, prop, "enum" if alt.typ == "str" else alt.typ,
        einheit=alt.einheit, beschreibung=alt.beschreibung, **grenzen, **kw,
    )  # fmt: skip


_K = _KANAL_PRAEFIX
_MODUS_SCHL = "allgemein.modus"

_EINTRAEGE: tuple[EinstellungsSpec, ...] = (
    # --- Allgemein (O15 2.1) ---
    _anzeige(
        _MODUS_SCHL,
        "Allgemein",
        "allgemein",
        "Mode",
        "enum",
        werte=_MODUS,
        quelle=_O15 + "2.1",
        beschreibung="Messmodus; R-090 gilt nur für Fft (Schreiben verweigert)",
    ),
    _bestehend(
        "mittelung.typ",
        "Allgemein",
        "Type",
        werte=_MITTELUNG,
        abhaengig_von=(_MODUS_SCHL,),
        quelle=_O15 + "2.1",
    ),
    _bestehend(
        "mittelung.anzahl",
        "Allgemein",
        "Count",
        abhaengig_von=("mittelung.typ",),
        quelle=_O15 + "2.1",
    ),
    _spec(
        "allgemein.auto_nachmessen",
        "Allgemein",
        "allgemein",
        "AutoRemeasure",
        "bool",
        abhaengig_von=(_MODUS_SCHL,),
        quelle=_O15 + "2.1",
        beschreibung="Automatisch nachmessen",
    ),
    _anzeige(
        "allgemein.auto_nachmessen_moeglich",
        "Allgemein",
        "allgemein",
        "IsAutoRemeasurePossible",
        "bool",
        quelle=_O15 + "2.1",
        beschreibung="Automatisches Nachmessen möglich",
    ),
    _spec(
        "allgemein.auto_nachmessen_bereich",
        "Allgemein",
        "allgemein",
        "AutoRemeasureAutoRange",
        "bool",
        abhaengig_von=("allgemein.auto_nachmessen",),
        quelle=_O15 + "2.1",
        beschreibung="Bei Overrange Vibrometerbereich anpassen (braucht Nachmessen)",
    ),
    _spec(
        "allgemein.pca",
        "Allgemein",
        "allgemein",
        "PrincipalComponentAnalysis",
        "bool",
        abhaengig_von=(_MODUS_SCHL,),
        quelle=_O15 + "2.1",
        beschreibung="Hauptkomponentenanalyse (Option PCA)",
    ),
    # --- Kanäle (O15 2.2) ---
    _spec(
        _K + "aktiv",
        "Kanäle",
        "kanal",
        "Active",
        "bool",
        quelle=_O15 + "2.2",
        beschreibung="Kanal aktiv",
    ),
    _spec(
        _K + "referenz",
        "Kanäle",
        "kanal",
        "Reference",
        "bool",
        abhaengig_von=(_K + "aktiv",),
        quelle=_O15 + "2.2",
        beschreibung="Kanal ist Referenz",
    ),
    _spec(
        _K + "referenzpunkt_index",
        "Kanäle",
        "kanal",
        "ReferencePointIndex",
        "int",
        minimum=1,
        abhaengig_von=(_K + "referenz",),
        quelle=_O15 + "2.2",
        beschreibung="Referenzpunkt (1-basiert; Bedeutung von 0 ungeklärt, daher nicht zulässig)",
    ),
    _spec(
        _K + "richtung",
        "Kanäle",
        "kanal",
        "DirectionOfVibration",
        "enum",
        werte=_RICHTUNG,
        quelle=_O15 + "2.2",
        beschreibung="Schwingrichtung",
    ),
    _spec(
        _K + "eingangsbereich_v",
        "Kanäle",
        "kanal",
        "InputRange",
        "float",
        einheit="V",
        minimum=0.0,
        minimum_exklusiv=True,
        quelle=_O15 + "2.2",
        beschreibung="Eingangsbereich; am Vibrometerkanal vom Gerät abgelehnt (Fehler je Feld)",
    ),
    _spec(
        _K + "kopplung",
        "Kanäle",
        "kanal",
        "InputCoupling",
        "enum",
        werte=_KOPPLUNG,
        abhaengig_von=(_K + "iepe",),
        quelle=_O15 + "2.2",
        beschreibung="Kopplung (IEPE schaltet automatisch auf AC: IEPE zuerst)",
    ),
    _spec(
        _K + "impedanz_ohm",
        "Kanäle",
        "kanal",
        "InputImpedance",
        "float",
        einheit="Ohm",
        minimum=0.0,
        minimum_exklusiv=True,
        quelle=_O15 + "2.2",
        beschreibung="Eingangsimpedanz (nur bestimmte Karte)",
    ),
    _spec(
        _K + "iepe",
        "Kanäle",
        "kanal",
        "ICPInput",
        "bool",
        quelle=_O15 + "2.2",
        beschreibung="IEPE (schaltet automatisch auf AC)",
    ),
    _spec(
        _K + "differenzeingang",
        "Kanäle",
        "kanal",
        "DifferentialInput",
        "bool",
        quelle=_O15 + "2.2",
        beschreibung="Differenzeingang",
    ),
    _spec(
        _K + "groesse",
        "Kanäle",
        "kanal",
        "Quantity",
        "enum",
        werte=_GROESSE,
        quelle=_O15 + "2.2",
        beschreibung="Physikalische Größe",
    ),
    _spec(
        _K + "kalibrierfaktor_si_je_v",
        "Kanäle",
        "kanal",
        "Calibration",
        "float",
        einheit="SI/V",
        nicht_null=True,
        abhaengig_von=(_K + "groesse",),
        quelle=_O15 + "2.2",
        beschreibung="Faktor (Kalibrierung, SI je Volt)",
    ),
    _anzeige(
        _K + "einheit",
        "Kanäle",
        "kanal",
        "Unit",
        "text",
        quelle=_O15 + "2.2",
        beschreibung="Einheit (r)",
    ),
    _anzeige(
        _K + "invertiert",
        "Kanäle",
        "kanal",
        "",
        "bool",
        quelle=_O15 + "2.2 / 4",
        beschreibung="Inv.: keine COM-Property gefunden; nur manuelle Angabe im Protokoll",
    ),
    _spec(
        _K + "name",
        "Kanäle",
        "kanal",
        "Name",
        "text",
        quelle=_O15 + "2.2",
        beschreibung="Kanalname",
    ),
    _spec(
        _K + "kurzname",
        "Kanäle",
        "kanal",
        "ShortName",
        "text",
        max_laenge=4,
        quelle=_O15 + "2.2",
        beschreibung="Kurzname (höchstens 4 Zeichen)",
    ),
    _anzeige(
        "hardware.teds_sensoren",
        "Kanäle",
        "hardware",
        "TedsSensors",
        "text",
        quelle=_O15 + "2.2",
        beschreibung="TEDS-Sensoren (nur lesen; Übernahme nicht per COM)",
    ),
    _anzeige(
        _K + "signalverzoegerung_s",
        "Kanäle",
        "kanal",
        "SignalDelay",
        "float",
        einheit="s",
        quelle=_O15 + "2.2",
        beschreibung="Signalverzögerung (Vibrometerkanal: aus Messbereich)",
    ),
    # --- Filter (O15 2.3) ---
    _spec(
        _K + "filter_typ",
        "Filter",
        "kanal",
        "DigitalFilter",
        "enum",
        werte=_FILTERTYP,
        staging="objekt",
        quelle=_O15 + "2.3",
        beschreibung="Filtertyp (neues Filterobjekt; ProgID offen, M0/V4)",
    ),
    _spec(
        _K + "filter_guete",
        "Filter",
        "kanal",
        "DigitalFilter.Quality",
        "enum",
        werte=_GUETE,
        abhaengig_von=(_K + "filter_typ",),
        quelle=_O15 + "2.3",
        beschreibung="Filtergüte",
    ),
    _spec(
        _K + "filter_eckfrequenz_hz",
        "Filter",
        "kanal",
        "DigitalFilter.CutoffFreq",
        "float",
        einheit="Hz",
        minimum=0.0,
        minimum_exklusiv=True,
        abhaengig_von=(_K + "filter_typ",),
        quelle=_O15 + "2.3",
        beschreibung="Soll-Eckfrequenz (Tief-/Hochpass: CutoffFreq, Band/Sperre: CutoffFreq1)",
    ),
    _spec(
        _K + "filter_eckfrequenz2_hz",
        "Filter",
        "kanal",
        "DigitalFilter.CutoffFreq2",
        "float",
        einheit="Hz",
        minimum=0.0,
        minimum_exklusiv=True,
        abhaengig_von=(_K + "filter_typ",),
        quelle=_O15 + "2.3",
        beschreibung="Zweite Soll-Eckfrequenz (Bandpass, Bandsperre)",
    ),
    _anzeige(
        _K + "filter_eckfrequenz_ist_hz",
        "Filter",
        "kanal",
        "",
        "float",
        einheit="Hz",
        quelle=_O15 + "2.3",
        beschreibung="Ist-Eckfrequenzen: keine COM-Property gefunden",
    ),
    _spec(
        _K + "intdiff_groesse",
        "Filter",
        "kanal",
        "IntDiffPhysicalQuantity",
        "enum",
        werte=_GROESSE,
        abhaengig_von=(_K + "groesse",),
        quelle=_O15 + "2.3",
        beschreibung="Int/Diff-Größe (gleich Größe = kein Integrieren/Differenzieren)",
    ),
    # --- Frequenz (O15 2.4); Reihenfolge: Bandbreite, Linien, Von, Bis ---
    _bestehend(
        "fft.bandbreite_hz",
        "Frequenz",
        "Bandwidth",
        staging="validator",
        stufen_quelle="bandbreiten_hz",
        abhaengig_von=(_MODUS_SCHL,),
        quelle=_O15 + "2.4",
    ),
    _bestehend(
        "fft.linien",
        "Frequenz",
        "Lines",
        staging="validator",
        stufen_quelle="linien",
        abhaengig_von=("fft.bandbreite_hz",),
        quelle=_O15 + "2.4",
    ),
    _spec(
        "fft.start_frequenz_hz",
        "Frequenz",
        "fft",
        "StartFrequency",
        "float",
        einheit="Hz",
        minimum=0.0,
        staging="validator",
        abhaengig_von=("fft.bandbreite_hz", "fft.linien"),
        quelle=_O15 + "2.4",
        beschreibung="Von",
    ),
    _spec(
        "fft.end_frequenz_hz",
        "Frequenz",
        "fft",
        "EndFrequency",
        "float",
        einheit="Hz",
        minimum=0.0,
        minimum_exklusiv=True,
        staging="validator",
        abhaengig_von=("fft.bandbreite_hz", "fft.linien", "fft.start_frequenz_hz"),
        quelle=_O15 + "2.4",
        beschreibung="Bis",
    ),
    _spec(
        "fft.ueberlappung_prozent",
        "Frequenz",
        "fft",
        "Overlap",
        "float",
        einheit="%",
        minimum=0.0,
        staging="validator",
        abhaengig_von=("fft.bandbreite_hz",),
        quelle=_O15 + "2.4",
        beschreibung="Überlappung (Grenzen vom Gerät, GetMinMaxOverlap)",
    ),
    _anzeige(
        "fft.abtastfrequenz_hz",
        "Frequenz",
        "fft",
        "SampleFrequency",
        "float",
        einheit="Hz",
        quelle=_O15 + "2.4",
        beschreibung="Abtastfrequenz (abgeleitet)",
    ),
    _anzeige(
        "fft.messzeit_s",
        "Frequenz",
        "fft",
        "SampleTime",
        "float",
        einheit="s",
        quelle=_O15 + "2.4",
        beschreibung="Messzeit (abgeleitet)",
    ),
    _anzeige(
        "fft.aufloesung_hz",
        "Frequenz",
        "fft",
        "SampleResolution",
        "float",
        einheit="Hz",
        quelle=_O15 + "2.4",
        beschreibung="Auflösung (abgeleitet)",
    ),
    _anzeige(
        "fft.linien_verwendet",
        "Frequenz",
        "fft",
        "",
        "int",
        quelle=_O15 + "2.4",
        beschreibung="Verwendete Linien zwischen Von und Bis (abgeleitet, keine Property)",
    ),
    # --- Fenster (O15 2.5) ---
    _spec(
        _K + "fensterfunktion",
        "Fenster",
        "kanal",
        "WindowFunction",
        "enum",
        werte=_FENSTER,
        abhaengig_von=(_MODUS_SCHL,),
        quelle=_O15 + "2.5",
        beschreibung="Fensterfunktion je Kanal",
    ),
    _anzeige(
        _K + "fensterparameter",
        "Fenster",
        "kanal",
        "WindowFunctionParams",
        "float_liste",
        abhaengig_von=(_K + "fensterfunktion",),
        quelle=_O15 + "2.5 / 4",
        beschreibung="Fensterparameter (nur Anzeige; kein Setter, nur .set/GUI)",
    ),
    _anzeige(
        _K + "fenster_rms_korrektur",
        "Fenster",
        "kanal",
        "WindowFunctionRMSCorrection",
        "float",
        quelle=_O15 + "2.5",
        beschreibung="RMS-Korrektur (Anzeige)",
    ),
    # --- Trigger (O15 2.6) ---
    _spec(
        "trigger.quelle",
        "Trigger",
        "trigger",
        "Source",
        "enum",
        werte=_TRIGGERQUELLE,
        quelle=_O15 + "2.6",
        beschreibung="Quelle (PSV schaltet bei unzulässiger Kombination still auf Aus: Rücklesen)",
    ),
    _spec(
        "trigger.flanke",
        "Trigger",
        "trigger",
        "Edge",
        "enum",
        werte=_FLANKE,
        abhaengig_von=("trigger.quelle",),
        quelle=_O15 + "2.6",
        beschreibung="Flanke",
    ),
    _spec(
        "trigger.pegel_prozent",
        "Trigger",
        "trigger",
        "Level",
        "float",
        einheit="%",
        minimum=-99.0,
        maximum=99.0,
        abhaengig_von=("trigger.quelle",),
        quelle=_O15 + "2.6",
        beschreibung="Schwelle in % vom Eingangsbereich",
    ),
    _spec(
        "trigger.vortrigger_prozent",
        "Trigger",
        "trigger",
        "PreTrigger",
        "float",
        einheit="%",
        abhaengig_von=("trigger.quelle",),
        quelle=_O15 + "2.6",
        beschreibung="Pretrigger in % der Messzeit (negativ = Posttrigger; Grenzen vom Gerät)",
    ),
    _spec(
        "trigger.analog_quellkanal",
        "Trigger",
        "trigger",
        "AnalogSourceChannel",
        "int",
        minimum=1,
        abhaengig_von=("trigger.quelle",),
        quelle=_O15 + "2.6",
        beschreibung="Analoger Quellkanal (1-basiert)",
    ),
    _spec(
        "trigger.phase_aus_referenz",
        "Trigger",
        "trigger",
        "PhaseFromRef",
        "bool",
        abhaengig_von=("trigger.quelle",),
        quelle=_O15 + "2.6",
        beschreibung="Phase aus Übertragungsfunktion",
    ),
    _anzeige(
        "trigger.vortrigger_min_prozent",
        "Trigger",
        "trigger",
        "PreTriggerMin",
        "float",
        einheit="%",
        quelle=_O15 + "3.2",
        beschreibung="Untere Grenze Pretrigger (Gerät)",
    ),
    _anzeige(
        "trigger.vortrigger_max_prozent",
        "Trigger",
        "trigger",
        "PreTriggerMax",
        "float",
        einheit="%",
        quelle=_O15 + "3.2",
        beschreibung="Obere Grenze Pretrigger (Gerät)",
    ),
    _anzeige(
        "trigger.vortrigger_moeglich",
        "Trigger",
        "trigger",
        "PreTriggerPossible",
        "bool",
        quelle=_O15 + "3.2",
        beschreibung="Pretrigger möglich (Gerät)",
    ),
    _anzeige(
        "trigger.gate_aux_in",
        "Trigger",
        "trigger",
        "",
        "bool",
        quelle=_O15 + "2.6 / 4",
        beschreibung="Gate-Signal AUX IN: keine Property (DigitalPorts), nur manuelle Angabe",
    ),
    # --- SE (O15 2.7) ---
    _spec(
        _K + "se_aktiv",
        "SE",
        "kanal",
        "SEActive",
        "bool",
        quelle=_O15 + "2.7",
        beschreibung="SE aktiv je Kanal",
    ),
    _spec(
        "se.modus",
        "SE",
        "se",
        "Mode",
        "enum",
        werte=_SE_MODUS,
        quelle=_O15 + "2.7",
        beschreibung="Qualität (Zuordnung der drei GUI-Stufen zu fünf Enum-Werten ungeklärt)",
    ),
    _spec(
        "se.speckle_tracking",
        "SE",
        "se",
        "SpeckleTracking",
        "bool",
        abhaengig_von=("kanal.*.se_aktiv",),
        quelle=_O15 + "2.7",
        beschreibung="Speckle Tracking (braucht SE am Vibrometerkanal)",
    ),
    _anzeige(
        "se.max_mittelungen",
        "SE",
        "se",
        "",
        "int",
        quelle=_O15 + "2.7",
        beschreibung="Maximale Anzahl Mittelungen: keine Property gefunden",
    ),
    # --- Vibrometer (O15 2.8): nur Messbereich und Trackingfilter schreibbar ---
    _spec(
        "vibrometer.messbereich",
        "Vibrometer",
        "vibrometer",
        "QuantitySettings.Range",
        "text",
        stufen_quelle="messbereiche",
        abhaengig_von=("fft.bandbreite_hz",),
        quelle=_O15 + "2.8",
        beschreibung="Geschwindigkeits-Messbereich (Name vom Gerät; Weg offen, M0/V2)",
    ),
    _spec(
        "vibrometer.trackingfilter",
        "Vibrometer",
        "vibrometer",
        "FilterSettings.Range",
        "text",
        stufen_quelle="trackingfilter",
        abhaengig_von=("fft.bandbreite_hz", "vibrometer.messbereich"),
        quelle=_O15 + "2.8",
        beschreibung="Trackingfilter (Name vom Gerät)",
    ),
    _anzeige(
        "vibrometer.hochpass",
        "Vibrometer",
        "vibrometer",
        "FilterSettings.Range[HighPass]",
        "text",
        quelle=_O15 + "2.8",
        beschreibung="Hochpass (nur Anzeige)",
    ),
    _anzeige(
        "vibrometer.tiefpass",
        "Vibrometer",
        "vibrometer",
        "FilterSettings.Range[LowPass]",
        "text",
        quelle=_O15 + "2.8",
        beschreibung="Tiefpass (nur Anzeige)",
    ),
    _anzeige(
        "vibrometer.bandbreitenbereich",
        "Vibrometer",
        "vibrometer",
        "BandwidthRange",
        "text",
        quelle=_O15 + "2.8",
        beschreibung="Bandbreitenbereich (je Frontend; nur Anzeige)",
    ),
    _anzeige(
        "vibrometer.max_geschwindigkeit",
        "Vibrometer",
        "vibrometer",
        "MaxVelocityRange",
        "text",
        quelle=_O15 + "2.8",
        beschreibung="Max. Geschwindigkeit (je Frontend; nur Anzeige)",
    ),
    _anzeige(
        "vibrometer.overrun",
        "Vibrometer",
        "vibrometer",
        "Overrun",
        "text",
        quelle=_O15 + "2.8",
        beschreibung="Overrun-Modus (je Frontend; nur Anzeige)",
    ),
    _anzeige(
        "vibrometer.clear_modus",
        "Vibrometer",
        "vibrometer",
        "DecoderClearMode",
        "text",
        quelle=_O15 + "2.8",
        beschreibung="Clear-Modus (je Frontend; nur Anzeige)",
    ),
    # --- Generator (O15 2.9): nur im Anregungsfenster, Schreiblogik erst M8 ---
    _generator(
        "generator.aktiv", "Active", "bool", quelle=_O15 + "2.9", beschreibung="Generator aktiv"
    ),
    _generator(
        "generator.signalausgabe_ein",
        "Acquisition.GeneratorsOn",
        "bool",
        quelle=_O15 + "2.9",
        beschreibung="Signalausgabe ein/aus (F6)",
    ),
    _generator(
        "generator.signalform",
        "Waveform",
        "enum",
        werte=_SIGNALFORM,
        staging="objekt",
        abhaengig_von=("generator.aktiv",),
        quelle=_O15 + "2.9",
        beschreibung="Signalform",
    ),
    _generator(
        "generator.frequenz_hz",
        "Waveform.Frequency",
        "float",
        einheit="Hz",
        minimum=0.0,
        minimum_exklusiv=True,
        abhaengig_von=("generator.signalform",),
        quelle=_O15 + "2.9",
        beschreibung="Frequenz (Sinus, Dreieck, Rechteck, Rampe, Benutzerdefiniert)",
    ),
    _generator(
        "generator.start_frequenz_hz",
        "Waveform.StartFrequency",
        "float",
        einheit="Hz",
        minimum=0.0,
        abhaengig_von=("generator.signalform",),
        quelle=_O15 + "2.9",
        beschreibung="Sweep/Chirp Start",
    ),
    _generator(
        "generator.end_frequenz_hz",
        "Waveform.EndFrequency",
        "float",
        einheit="Hz",
        minimum=0.0,
        abhaengig_von=("generator.signalform",),
        quelle=_O15 + "2.9",
        beschreibung="Sweep/Chirp Ende",
    ),
    _generator(
        "generator.sweep_zeit_s",
        "Waveform.SweepTime",
        "float",
        einheit="s",
        minimum=0.0,
        minimum_exklusiv=True,
        abhaengig_von=("generator.signalform",),
        quelle=_O15 + "2.9",
        beschreibung="Sweep-Zeit",
    ),
    _generator(
        "generator.burst_start_prozent",
        "Waveform.BurstStartEx",
        "float",
        einheit="%",
        minimum=0.0,
        abhaengig_von=("generator.signalform",),
        quelle=_O15 + "2.9",
        beschreibung="Burst-Start (Chirp, Random)",
    ),
    _generator(
        "generator.burst_laenge_prozent",
        "Waveform.BurstLengthEx",
        "float",
        einheit="%",
        minimum=0.0,
        abhaengig_von=("generator.signalform",),
        quelle=_O15 + "2.9",
        beschreibung="Burst-Länge (Chirp, Random)",
    ),
    _generator(
        "generator.korrekturdatei_aktiv",
        "UseAmplitudeCorrection",
        "bool",
        quelle=_O15 + "2.9",
        beschreibung="Korrekturdatei Amplitude verwenden",
    ),
    _generator(
        "generator.einschwingzeit_s",
        "SteadyStateTime",
        "float",
        einheit="s",
        minimum=0.0,
        quelle=_O15 + "2.9",
        beschreibung="Warten auf stationären Zustand",
    ),
    _generator(
        "generator.amplitude_v",
        "Amplitude",
        "float",
        einheit="V",
        minimum=0.0,
        minimum_exklusiv=True,
        quelle=_O15 + "2.9",
        beschreibung="Amplitude (Spitze; Grenze gibt der Nutzer an, höchstens 10 V)",
    ),
    _generator(
        "generator.offset_v",
        "Offset",
        "float",
        einheit="V",
        quelle=_O15 + "2.9",
        beschreibung="Offset (PSV kann ihn selbst ändern: Rücklesen)",
    ),
    _anzeige(
        "generator.signal_begrenzen",
        "Generator",
        "generator",
        "",
        "bool",
        quelle=_O15 + "2.9 / 4",
        beschreibung="Signal begrenzen (Min/Max): keine Property, nur manuelle Angabe",
    ),
)

EINSTELLUNGSKATALOG = Einstellungskatalog(_EINTRAEGE)
"""Standardkatalog der neun Reiter (Modus FFT)."""
