"""Einstellungen am Gerät setzen, zurücklesen und vergleichen (R-090, PL-090 M4).

Fachlogik ohne Thread und ohne Oberfläche; die Steuerung (:class:`~ldv_automation.ablauf.
steuerung.Steuerung`) ruft :func:`wende_einstellungen_an` im Geräte-Thread auf.

Ablauf (Sicherheitsvorgaben RV-M2M3, Nutzerentscheidung):

1. Alle Schlüssel gegen den Katalog prüfen (Anzeigefelder ``nur_lesen`` und Generatorfelder
   ``nur_anregung`` werden abgelehnt, Wert, Stufenliste und Kanalindex gegen die Gerätestufen).
   Ein ungültiges Feld lehnt die ganze Anforderung ab; es wird nichts geschrieben.
2. Schreibreihenfolge aus dem Katalog (Abhängigkeiten, ``schreibreihenfolge``).
3. Gesamtzustand vorher lesen (alle lesbaren Katalogfelder außer Generator).
4. **Gerätezustand lesen; nur bei ``GESTOPPT`` wird geschrieben**, sonst Ablehnung ohne Schreiben.
   Der Adapter prüft das nicht selbst (siehe ``Messgeraet.setze_parameter``).
5. ``setze_parameter`` (FFT-Block atomar im Adapter). Bei :class:`EinstellungsFehler` werden
   ``felder`` und ``gesetzt`` ausgewertet, bei anderen Gerätefehlern der Teilzustand gelesen.
6. Gesamtzustand nachlesen, Soll/Ist je Feld vergleichen, still geänderte Felder melden.

Es wird weder ein Generator noch der Laser noch ein Scan angesprochen.

Zurücklesen (PL-090b, M4b): :func:`lies_einstellungen` liest Gerätestufen und den Gesamtstand
ohne zu schreiben und liefert eine :class:`EinstellungsLesung`.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, TypeAlias, TypeVar, cast

from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG,
    Einstellungskatalog,
    EinstellungsSpec,
    EinstellungsWert,
    GeraeteStufen,
)
from ldv_automation.domaene.parameter import REL_TOL_ZURUECKLESEN, ParameterWert
from ldv_automation.geraet.schnittstelle import (
    EinstellungenGesperrtFehler,
    EinstellungsFehler,
    GeraeteFehler,
    GeraeteZustand,
    GeraetNichtBereitFehler,
    Messgeraet,
    VerweigertFehler,
    ZeitlimitFehler,
    ist_einstellungen_gesperrt_text,
)
from ldv_automation.protokoll.messprotokoll import einstellungsstand_zu_dict, zeitstempel

_T = TypeVar("_T")

FeldStatus: TypeAlias = Literal[
    "gesetzt", "abweichung", "nicht_gesetzt", "nicht_lesbar", "fehler", "abgelehnt"
]
"""Status je angefordertem Feld: ``gesetzt`` (Ist = Soll), ``abweichung`` (geschrieben, Ist ≠ Soll,
z. B. eingerastet), ``nicht_gesetzt`` (nicht geschrieben, Ist ungeaendert), ``nicht_lesbar`` (Ist
nach dem Schreiben nicht lesbar), ``fehler`` (Fehler je Feld vom Gerät), ``abgelehnt`` (Feld
ungültig, nichts geschrieben)."""

GesamtStatus: TypeAlias = Literal["gesetzt", "abweichung", "teilweise", "fehler", "abgelehnt"]
"""Gesamtstatus: ``gesetzt`` (alle Felder Ist = Soll), ``abweichung`` (alle geschrieben, mindestens
ein Ist ≠ Soll), ``teilweise`` (Teilzustand: ein Teil geschrieben, Fehler je Feld),
``fehler`` (Gerätefehler, Zustand nur nachgelesen), ``abgelehnt`` (nichts geschrieben)."""

ERGEBNIS_HINWEIS = (
    "Soll: Anforderung, Ist: nach dem Schreiben von PSV zurückgelesen. 'still_geaendert': "
    "nicht angeforderte Felder, deren Wert sich durch das Setzen geändert hat (PSV-Abhängigkeiten, "
    "Anzeigefelder). Nicht lesbare Felder sind nicht Teil des Vergleichs."
)

Aufruf: TypeAlias = Callable[[str, Callable[[], _T]], _T]
"""Führt einen Geräteaufruf mit Dauermessung aus (:meth:`Steuerung._aufruf`)."""


@dataclass(frozen=True, kw_only=True)
class FeldErgebnis:
    """Soll, Ist und Status eines Feldes.

    Parameters
    ----------
    schluessel : str
        Katalogschlüssel (Kanalfelder ``kanal.<i>.<feld>``).
    soll : object
        Angeforderter Wert (``None`` bei still geänderten Feldern).
    vorher, ist : object
        Wert vor dem Schreiben bzw. von PSV zurückgelesener Wert (``None``: nicht lesbar).
    status : str
        Siehe :data:`FeldStatus`; bei still geänderten Feldern ``still_geaendert``.
    text : str or None
        Meldung (Fehlertext, Grund der Ablehnung, Hinweis).
    einheit : str
        Einheit des Katalogeintrags (leer: einheitenlos oder unbekannt).
    """

    schluessel: str
    soll: object = None
    vorher: object = None
    ist: object = None
    status: str = "gesetzt"
    text: str | None = None
    einheit: str = ""

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form (Tupel werden zu Listen)."""
        return {
            "schluessel": self.schluessel,
            "einheit": self.einheit,
            "soll": _json(self.soll),
            "vorher": _json(self.vorher),
            "ist": _json(self.ist),
            "status": self.status,
            "text": self.text,
        }


@dataclass(frozen=True, kw_only=True)
class EinstellungsErgebnis:
    """Ergebnis eines :func:`wende_einstellungen_an`-Aufrufs.

    Parameters
    ----------
    anfrage : int
        Laufende Nummer der Anfrage (Steuerung).
    status : str
        Siehe :data:`GesamtStatus`.
    meldung : str or None
        Klartext zum Gesamtstatus (Ablehnungsgrund, Fehlertexte).
    felder : tuple of FeldErgebnis
        Angeforderte Felder in Schreibreihenfolge (bei Ablehnung in Anforderungsreihenfolge).
    still_geaendert : tuple of FeldErgebnis
        Nicht angeforderte Felder, deren Wert sich geändert hat.
    nicht_lesbar : mapping
        Felder des Gesamtzustands, die nicht lesbar waren, mit Grund (nachher).
    geraetezustand : str or None
        Gelesener Gerätezustand unmittelbar vor dem Schreiben (``None``: nicht gelesen).
    einstellungsstand : mapping or None
        Vollständiger Stand nach dem Schreiben (:func:`einstellungsstand_zu_dict`).
    zeit : datetime
        Zeitpunkt des Abschlusses.
    teilzustand : bool
        ``True``, wenn nach einem Fehler möglicherweise ein Teil geschrieben wurde.
    gesperrt : bool
        ``True``, wenn PSV die Einstellungen als gesperrt gemeldet hat
        (:class:`EinstellungenGesperrtFehler` bzw. der belegte Fehlertext an einem Feld); nicht
        Teil von :meth:`als_dict` (Protokollformat unverändert).
    """

    anfrage: int
    status: GesamtStatus
    meldung: str | None
    felder: tuple[FeldErgebnis, ...]
    zeit: datetime
    still_geaendert: tuple[FeldErgebnis, ...] = ()
    nicht_lesbar: Mapping[str, str] | None = None
    geraetezustand: str | None = None
    einstellungsstand: Mapping[str, object] | None = None
    teilzustand: bool = False
    gesperrt: bool = False

    @property
    def ok(self) -> bool:
        """``True``, wenn alle angeforderten Felder gesetzt sind und Ist = Soll gilt."""
        return self.status == "gesetzt"

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form für Ereignis- und Messprotokoll."""
        return {
            "anfrage": self.anfrage,
            "status": self.status,
            "meldung": self.meldung,
            "zeit": zeitstempel(self.zeit),
            "geraetezustand": self.geraetezustand,
            "teilzustand": self.teilzustand,
            "felder": [f.als_dict() for f in self.felder],
            "still_geaendert": [f.als_dict() for f in self.still_geaendert],
            "nicht_lesbar": dict(self.nicht_lesbar) if self.nicht_lesbar is not None else None,
            "einstellungsstand": (
                dict(self.einstellungsstand) if self.einstellungsstand is not None else None
            ),
            "hinweis": ERGEBNIS_HINWEIS,
        }

    def text(self) -> str:
        """Kurzer Klartext für Meldungen und Fehlertexte."""
        zeilen = [f"Einstellungen: {self.status}" + (f" ({self.meldung})" if self.meldung else "")]
        for f in self.felder:
            if f.status != "gesetzt":
                zeilen.append(f"  {f.schluessel}: {f.status}, Soll {f.soll!r}, Ist {f.ist!r}")
                if f.text:
                    zeilen[-1] += f" - {f.text}"
        return "\n".join(zeilen)


def _json(wert: object) -> object:
    return list(wert) if isinstance(wert, tuple) else wert


def abgelehnt(
    anfrage: int, meldung: str, zeit: datetime, felder: tuple[FeldErgebnis, ...] = ()
) -> EinstellungsErgebnis:
    """Ergebnis ``abgelehnt``: nichts wurde geschrieben."""
    return EinstellungsErgebnis(
        anfrage=anfrage, status="abgelehnt", meldung=meldung, felder=felder, zeit=zeit
    )


def gleich(soll: object, ist: object) -> bool:
    """Soll/Ist-Vergleich: ``bool`` und Text exakt, Zahlen mit ``REL_TOL_ZURUECKLESEN``.

    Gleitkommawerte werden als VT_R8 ohne Rundung übertragen (siehe ``parameter.py``); die
    Toleranz fängt nur Darstellungsunterschiede ab, Einrasten liegt weit darüber. ``abs_tol``
    ist 0: Soll 0 verlangt Ist 0.
    """
    if isinstance(soll, bool) or isinstance(ist, bool):
        return type(soll) is type(ist) and soll == ist
    if isinstance(soll, tuple) and isinstance(ist, tuple):
        return len(soll) == len(ist) and all(gleich(a, b) for a, b in zip(soll, ist, strict=True))
    if isinstance(soll, int | float) and isinstance(ist, int | float):
        return math.isclose(soll, ist, rel_tol=REL_TOL_ZURUECKLESEN, abs_tol=0.0)
    return bool(soll == ist)


def _stufen(geraet: Messgeraet, aufruf: Aufruf[object]) -> GeraeteStufen:
    """Liest die Gerätestufen (``Messgeraet.lies_geraetestufen``)."""
    return cast("GeraeteStufen", aufruf("lies_geraetestufen", geraet.lies_geraetestufen))


def lesbare_schluessel(
    katalog: Einstellungskatalog, stufen: GeraeteStufen
) -> tuple[list[str], dict[str, EinstellungsSpec]]:
    """Alle Schlüssel des Gesamtzustands: lesbare Katalogeinträge außer Generator.

    Generatorfelder sind nur im Anregungsfenster lesbar (Adapter), werden hier also nicht
    gelesen; der Generatorzustand steht im ``einstellungsstand``. Kanalfelder werden für alle
    ``kanal_anzahl`` Kanäle erzeugt.
    """
    schluessel: list[str] = []
    specs: dict[str, EinstellungsSpec] = {}
    kanaele = stufen.kanal_anzahl or 0
    for spec in katalog:
        if spec.reiter == "Generator" or not spec.lesbar or not spec.com_property:
            continue
        if spec.kanalbezogen:
            for i in range(1, kanaele + 1):
                k = spec.schluessel_fuer(i)
                schluessel.append(k)
                specs[k] = spec
        else:
            schluessel.append(spec.schluessel)
            specs[spec.schluessel] = spec
    return schluessel, specs


def _lies_gesamt(
    geraet: Messgeraet, schluessel: list[str], aufruf: Aufruf[object]
) -> tuple[dict[str, ParameterWert], dict[str, str]]:
    """Liest ``schluessel``; nicht lesbare Felder bleiben mit Grund außen vor (kein Abbruch)."""
    try:
        werte = cast(
            "Mapping[str, ParameterWert]",
            aufruf("lies_parameter", lambda: geraet.lies_parameter(tuple(schluessel))),
        )
        return dict(werte), {}
    except EinstellungsFehler as fehler:
        return dict(fehler.werte), dict(fehler.felder)
    except ZeitlimitFehler:
        raise
    except GeraeteFehler as fehler:
        return {}, dict.fromkeys(schluessel, f"Lesen scheiterte: {fehler.text}")


@dataclass(frozen=True, kw_only=True)
class EinstellungsLesung:
    """Ergebnis eines reinen Lesens des Einstellungsstands (:func:`lies_einstellungen`).

    Erfüllt das Protokoll ``LesungBild`` der Oberfläche (``gui/einstellungen_modell.py``).

    Parameters
    ----------
    anfrage : int
        Laufende Nummer der Anfrage (Steuerung; dieselbe Zählung wie ``setze_einstellungen``).
    ok : bool
        ``True``, wenn Gerätestufen und Gesamtstand gelesen wurden. Einzelne nicht lesbare
        Felder (:attr:`nicht_lesbar`) ändern daran nichts.
    meldung : str or None
        Klartext bei Fehler, Ablehnung oder Hinweis.
    werte : mapping
        Gelesene Werte je Katalogschlüssel (Kanalfelder ``kanal.<i>.<feld>``).
    nicht_lesbar : mapping
        Felder, die nicht gelesen werden konnten, mit Grund.
    stufen : GeraeteStufen or None
        Gerätestufen und Kanalanzahl (``None``: nicht gelesen).
    zeit : datetime
        Zeitpunkt des Abschlusses.
    geraetezustand : str or None
        Gelesener Gerätezustand zum Zeitpunkt der Lesung (``None``: nicht gelesen). Lesen ist
        auch bei fremder Messung erlaubt; der Zustand wird nur vermerkt.
    """

    anfrage: int
    ok: bool
    meldung: str | None
    zeit: datetime
    werte: Mapping[str, object] = field(default_factory=dict)
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)
    stufen: GeraeteStufen | None = None
    geraetezustand: str | None = None

    @property
    def gesperrt(self) -> bool:
        """``True``, wenn PSV die Lesung ganz oder bei einzelnen Feldern als gesperrt meldete.

        Eine solche Lesung gilt für die Dialogsperre der Oberfläche **nicht** als erfolgreiches
        Zurücklesen (KORR-GUI-2 Befund 2), auch wenn :attr:`ok` ``True`` ist.
        """
        return ist_einstellungen_gesperrt_text(self.meldung) or any(
            ist_einstellungen_gesperrt_text(t) for t in self.nicht_lesbar.values()
        )

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form für Ereignis und Protokoll (Tupel werden zu Listen)."""
        stufen = self.stufen
        return {
            "anfrage": self.anfrage,
            "ok": self.ok,
            "meldung": self.meldung,
            "zeit": zeitstempel(self.zeit),
            "geraetezustand": self.geraetezustand,
            "werte": {k: _json(v) for k, v in self.werte.items()},
            "nicht_lesbar": dict(self.nicht_lesbar),
            "stufen": (
                None
                if stufen is None
                else {
                    "bandbreiten_hz": _json(stufen.bandbreiten_hz),
                    "linien": _json(stufen.linien),
                    "messbereiche": _json(stufen.messbereiche),
                    "trackingfilter": _json(stufen.trackingfilter),
                    "kanal_anzahl": stufen.kanal_anzahl,
                }
            ),
        }

    def text(self) -> str:
        """Kurzer Klartext für Meldungen."""
        kopf = "Einstellungen gelesen" if self.ok else "Einstellungen nicht gelesen"
        zeile = f"{kopf}: {len(self.werte)} Felder, {len(self.nicht_lesbar)} nicht lesbar"
        return zeile + (f" ({self.meldung})" if self.meldung else "")


def lies_einstellungen(
    geraet: Messgeraet,
    *,
    aufruf: Aufruf[object],
    jetzt: Callable[[], datetime],
    anfrage: int = 0,
    katalog: Einstellungskatalog = EINSTELLUNGSKATALOG,
) -> EinstellungsLesung:
    """Liest Gerätestufen und Gesamtstand (alle lesbaren Katalogfelder außer Generator).

    Rein lesend. Nicht lesbare Einzelfelder (z. B. ``InputRange`` am Vibrometerkanal) stehen in
    :attr:`EinstellungsLesung.nicht_lesbar`, ``ok`` bleibt ``True``, wenn der Rest gelesen
    wurde. Generatorfelder werden nicht gelesen (nur im Anregungsfenster lesbar) und fehlen in
    ``werte`` und ``nicht_lesbar``.

    Parameters
    ----------
    geraet : Messgeraet
        Verbundenes Gerät (Simulator oder Adapter).
    aufruf : callable
        ``aufruf(methode, funktion)``: führt einen Geräteaufruf mit Dauermessung aus
        (:class:`ZeitlimitFehler` bei Hänger, wird nicht gefangen).
    jetzt : callable
        Zeitquelle für den Zeitstempel.
    anfrage : int
        Laufende Nummer (nur für das Ergebnis).
    katalog : Einstellungskatalog
        Katalog (Standard: :data:`EINSTELLUNGSKATALOG`).

    Returns
    -------
    EinstellungsLesung
        Immer ein Ergebnis; ``ok = False`` bei nicht lesbaren Stufen oder nicht lesbarem
        Gesamtstand (Gerätefehler).

    Raises
    ------
    ZeitlimitFehler
        Wenn ein Geräteaufruf hängt; der Aufrufer behandelt das Gerät als verloren.
    """
    try:
        stufen = _stufen(geraet, aufruf)
    except ZeitlimitFehler:
        raise
    except GeraeteFehler as fehler:
        return EinstellungsLesung(
            anfrage=anfrage,
            ok=False,
            meldung=f"Gerätestufen nicht lesbar: {fehler.text}",
            zeit=jetzt(),
        )
    schluessel, _ = lesbare_schluessel(katalog, stufen)
    werte, nicht_lesbar = _lies_gesamt(geraet, schluessel, aufruf)
    for k in schluessel:  # Invariante: jeder lesbare Schlüssel steht in werte oder nicht_lesbar
        if k not in werte and k not in nicht_lesbar:
            nicht_lesbar[k] = "Gerät lieferte keinen Wert"
    zustand_text: str | None
    try:
        zustand_text = cast("GeraeteZustand", aufruf("zustand", geraet.zustand)).value
    except ZeitlimitFehler:
        raise
    except GeraeteFehler:
        zustand_text = None
    ok = bool(werte) or not schluessel
    meldung: str | None = None
    if not ok:
        grund = next(iter(nicht_lesbar.values()), "unbekannter Grund")
        meldung = f"Gesamtstand nicht lesbar: {grund}"
    return EinstellungsLesung(
        anfrage=anfrage,
        ok=ok,
        meldung=meldung,
        zeit=jetzt(),
        werte=werte,
        nicht_lesbar=nicht_lesbar,
        stufen=stufen,
        geraetezustand=zustand_text,
    )


def wende_einstellungen_an(
    geraet: Messgeraet,
    soll: Mapping[str, object],
    *,
    aufruf: Aufruf[object],
    jetzt: Callable[[], datetime],
    anfrage: int = 0,
    katalog: Einstellungskatalog = EINSTELLUNGSKATALOG,
) -> EinstellungsErgebnis:
    """Setzt Einstellungen, liest den Gesamtzustand zurück und vergleicht Soll und Ist.

    Parameters
    ----------
    geraet : Messgeraet
        Verbundenes Gerät (Simulator oder Adapter).
    soll : mapping
        Katalogschlüssel → Sollwert.
    aufruf : callable
        ``aufruf(methode, funktion)``: führt einen Geräteaufruf mit Dauermessung aus
        (:class:`ZeitlimitFehler` bei Hänger, wird nicht gefangen).
    jetzt : callable
        Zeitquelle für den Zeitstempel.
    anfrage : int
        Laufende Nummer (nur für das Ergebnis).
    katalog : Einstellungskatalog
        Katalog (Standard: :data:`EINSTELLUNGSKATALOG`).

    Returns
    -------
    EinstellungsErgebnis
        Immer ein Ergebnis; Ablehnung und Teilfehler stehen im ``status``.

    Raises
    ------
    ZeitlimitFehler
        Wenn ein Geräteaufruf hängt; der Aufrufer behandelt das Gerät als verloren.
    """
    if not isinstance(soll, Mapping):
        return abgelehnt(
            anfrage,
            f"Einstellungen müssen eine Zuordnung sein, erhalten {type(soll).__name__}",
            jetzt(),
        )
    if not soll:
        return abgelehnt(anfrage, "keine Einstellungen angegeben", jetzt())

    # 1. Stufen und Prüfung gegen den Katalog (nichts wird geschrieben)
    try:
        stufen = _stufen(geraet, aufruf)
    except ZeitlimitFehler:
        raise  # Hänger: Gerät verloren (Steuerung), nichts geschrieben
    except GeraeteFehler as fehler:
        return abgelehnt(
            anfrage,
            f"Gerätestufen nicht lesbar (fail-closed, nichts geschrieben): {fehler.text}",
            jetzt(),
        )
    normal: dict[str, EinstellungsWert] = {}
    probleme: dict[str, str] = {}
    for schluessel, wert in soll.items():
        try:
            spec, _ = katalog.loese(schluessel, stufen)
            if spec.schreibbarkeit == "nur_lesen":
                raise ValueError(f"Einstellung '{schluessel}' ist nur Anzeige (nicht schreibbar)")
            if spec.schreibbarkeit == "nur_anregung":
                raise ValueError(
                    f"Einstellung '{schluessel}' ist ein Generatorfeld und hier nicht setzbar "
                    "(nur im Anregungsfenster, nicht Teil dieser Schnittstelle)"
                )
            normal[schluessel] = spec.pruefe(wert, stufen)
        except ValueError as fehler:
            probleme[str(schluessel)] = str(fehler)
    if probleme:
        felder = tuple(
            FeldErgebnis(
                schluessel=k,
                soll=v,
                status="abgelehnt" if k in probleme else "nicht_gesetzt",
                text=probleme.get(k),
            )
            for k, v in soll.items()
        )
        return abgelehnt(
            anfrage,
            "Anforderung abgelehnt, nichts geschrieben: " + "; ".join(probleme.values()),
            jetzt(),
            felder,
        )
    try:
        ordnung = katalog.schreibreihenfolge(normal, stufen)
    except ValueError as fehler:
        return abgelehnt(anfrage, f"Schreibreihenfolge nicht bestimmbar: {fehler}", jetzt())

    # 2. Gesamtzustand vorher
    alle, specs = lesbare_schluessel(katalog, stufen)
    angefordert_specs = {k: katalog.loese(k, stufen)[0] for k in ordnung}
    specs.update(angefordert_specs)
    fehlende = [k for k in ordnung if k not in alle]
    alle = alle + fehlende
    vorher, _ = _lies_gesamt(geraet, alle, aufruf)

    # 3. STOPPED-Pflicht unmittelbar vor dem Schreiben
    try:
        zustand = cast("GeraeteZustand", aufruf("zustand", geraet.zustand))
    except ZeitlimitFehler:
        raise
    except GeraeteFehler as fehler:
        return abgelehnt(
            anfrage, f"Gerätezustand nicht lesbar, nichts geschrieben: {fehler.text}", jetzt()
        )
    if zustand is not GeraeteZustand.GESTOPPT:
        return EinstellungsErgebnis(
            anfrage=anfrage,
            status="abgelehnt",
            zeit=jetzt(),
            geraetezustand=zustand.value,
            meldung=(
                f"Gerät nicht gestoppt (Zustand {zustand.value}); Einstellungen werden nur im "
                "Zustand 'gestoppt' geschrieben, nichts geschrieben"
            ),
            felder=tuple(
                FeldErgebnis(
                    schluessel=k,
                    soll=normal[k],
                    vorher=vorher.get(k),
                    ist=vorher.get(k),
                    status="nicht_gesetzt",
                    einheit=specs[k].einheit,
                )
                for k in ordnung
            ),
        )

    # 4. Schreiben
    schreib_fehler: dict[str, str] = {}
    gesetzt: set[str] | None = None
    ausnahme: GeraeteFehler | None = None
    try:
        aufruf(
            "setze_parameter",
            # cast: ``ParameterWert`` kennt bool (ist int) und Tupel nicht; der Adapter nimmt sie an
            lambda: geraet.setze_parameter(
                cast("Mapping[str, ParameterWert]", {k: normal[k] for k in ordnung})
            ),
        )
    except ZeitlimitFehler:
        raise
    except EinstellungsFehler as fehler:
        ausnahme = fehler
        schreib_fehler = dict(fehler.felder)
        gesetzt = set(fehler.gesetzt)
    except GeraeteFehler as fehler:
        ausnahme = fehler

    # 5. Nachlesen (auch im Fehlerfall: Teilzustand)
    nachher, nicht_lesbar = _lies_gesamt(geraet, alle, aufruf)
    stand_dict: dict[str, object] | None = None
    stand_text = ""
    try:
        stand = aufruf("lies_einstellungsstand", geraet.lies_einstellungsstand)
        stand_dict = einstellungsstand_zu_dict(stand)  # type: ignore[arg-type]
    except ZeitlimitFehler:
        raise
    except GeraeteFehler as fehler:
        stand_text = f"; Einstellungsstand nicht lesbar: {fehler.text}"

    ergebnisfelder: list[FeldErgebnis] = []
    for k in ordnung:
        s, v, ist = normal[k], vorher.get(k), nachher.get(k)
        text: str | None = None
        if k in schreib_fehler:
            status: FeldStatus = "fehler"
            text = schreib_fehler[k]
        elif k not in nachher:
            status = "nicht_lesbar"
            text = nicht_lesbar.get(k, "Ist nicht lesbar")
        elif gleich(s, ist):
            status = "gesetzt"
        elif ausnahme is not None and k in vorher and gleich(v, ist):
            status = "nicht_gesetzt"
            text = "Wert ungeaendert (nicht geschrieben)"
        else:
            status = "abweichung"
            text = "PSV hat einen anderen Wert übernommen (Einrasten oder Abhängigkeit)"
        ergebnisfelder.append(
            FeldErgebnis(
                schluessel=k,
                soll=s,
                vorher=v,
                ist=ist,
                status=status,
                text=text,
                einheit=specs[k].einheit,
            )
        )

    still: list[FeldErgebnis] = []
    angefordert = set(ordnung)
    for k in alle:
        if k in angefordert or k not in vorher or k not in nachher:
            continue
        if not gleich(vorher[k], nachher[k]):
            still.append(
                FeldErgebnis(
                    schluessel=k,
                    vorher=vorher[k],
                    ist=nachher[k],
                    status="still_geaendert",
                    einheit=specs[k].einheit if k in specs else "",
                    text="Anzeigefeld" if k in specs and specs[k].ist_anzeige else None,
                )
            )

    return _gesamt(
        anfrage,
        ergebnisfelder,
        still,
        ausnahme,
        gesetzt,
        zustand,
        stand_dict,
        stand_text,
        nicht_lesbar,
        jetzt(),
    )


def _gesamt(
    anfrage: int,
    felder: list[FeldErgebnis],
    still: list[FeldErgebnis],
    ausnahme: GeraeteFehler | None,
    gesetzt: set[str] | None,
    zustand: GeraeteZustand,
    stand: dict[str, object] | None,
    stand_text: str,
    nicht_lesbar: Mapping[str, str],
    zeit: datetime,
) -> EinstellungsErgebnis:
    geaendert = [
        f for f in felder if f.status in ("gesetzt", "abweichung") and not gleich(f.vorher, f.ist)
    ]
    meldung: str | None = None
    status: GesamtStatus
    teilzustand = False
    if ausnahme is None:
        if all(f.status == "gesetzt" for f in felder):
            status = "gesetzt"
        else:
            status = "abweichung"
            meldung = "Ist weicht vom Soll ab: " + "; ".join(
                f"{f.schluessel} ({f.status})" for f in felder if f.status != "gesetzt"
            )
    else:
        meldung = ausnahme.text
        if isinstance(ausnahme, VerweigertFehler | GeraetNichtBereitFehler) and not geaendert:
            status = "abgelehnt"
            meldung = f"Gerät verweigert das Schreiben, nichts geändert: {ausnahme.text}"
        elif isinstance(ausnahme, EinstellungsFehler):
            teilzustand = bool(gesetzt) or bool(geaendert)
            status = "teilweise" if teilzustand else "fehler"
            meldung = f"Fehler je Feld: {ausnahme.text}"
        else:
            teilzustand = bool(geaendert)
            status = "teilweise" if teilzustand else "fehler"
        if teilzustand:
            meldung += " - Teilzustand: einige Felder wurden bereits geschrieben (siehe felder)"
    if stand_text:
        meldung = (meldung or "") + stand_text
    gesperrt = ausnahme is not None and (
        isinstance(ausnahme, EinstellungenGesperrtFehler)
        or ist_einstellungen_gesperrt_text(ausnahme.text)
        or any(ist_einstellungen_gesperrt_text(f.text) for f in felder)
    )
    return EinstellungsErgebnis(
        anfrage=anfrage,
        status=status,
        meldung=meldung,
        felder=tuple(felder),
        still_geaendert=tuple(still),
        nicht_lesbar=dict(nicht_lesbar),
        geraetezustand=zustand.value,
        einstellungsstand=stand,
        zeit=zeit,
        teilzustand=teilzustand,
        gesperrt=gesperrt,
    )
