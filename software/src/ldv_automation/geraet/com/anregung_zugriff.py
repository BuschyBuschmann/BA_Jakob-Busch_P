"""Generator und Anregung am COM-Objekt (PL-090 M8, ADR-035); Gerätezugriff des Adapters.

Dieses Modul schreibt und liest nur über den Whitelist-Proxy; die Zustandsmaschine (AUS,
VORBEREITET, AUSGABE, STOPPEND, FEHLER) und der Stoppweg liegen im Ablauf
(:mod:`ldv_automation.ablauf.anregung`). Hier sitzt der **Selbstschutz des Geräts**, der auch ohne
den Ablauf greift: Das Anregungsfenster (``kontext.anregung_phase``) und die Ausgabefreigabe
(``kontext.ausgabe_bereit``) werden nur in dieser Klasse gesetzt; die Richtlinie
(:mod:`~ldv_automation.geraet.com.richtlinie`, S18-S20) prüft sie bei jedem Zugriff nochmals.

Phasen des Fensters: ``None`` (zu), ``"vorbereitet"`` (Parameter schreibbar, Ausgabe aus),
``"ausgabe"`` (ab dem Versuch, ``GeneratorsOn = True`` zu schreiben: Ausgabe läuft oder ist
unklar; nur noch Abschalten und Stop).

Nicht belegt (am Gerät zu prüfen, O15 5.2, V7): ob ``Stop`` den Generator abschaltet, ob ``Start``
bei ``Active = True`` den Generator selbst startet, und die ProgIDs der Signalformen (O15 V6;
Konfiguration ohne Standardwert). ``Generator.Active`` wird nur geschrieben, wenn
``GeneratorSoll.aktiv`` gesetzt ist (Messweg des Skripts, ADR-051); die Probe lässt es unberührt.
Die Amplitudengrenze darf :data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V` nicht
überschreiten.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    REL_TOL_ZURUECKLESEN,
    ist_endliche_zahl,
)
from ldv_automation.geraet.com.konstanten import AcqStartMode, AcqState
from ldv_automation.geraet.com.richtlinie import (
    ANREGUNG_AUSGABE,
    ANREGUNG_VORBEREITET,
    ganzzahl_oder_none,
)
from ldv_automation.geraet.com.whitelist import (
    ComFehler,
    ProxyKontext,
    Richtlinie,
    WhitelistProxy,
    oeffne,
)
from ldv_automation.geraet.schnittstelle import (
    AbweichungFehler,
    GeneratorLesung,
    GeneratorSoll,
    GeraeteFehler,
    GeraetNichtBereitFehler,
    VerweigertFehler,
)

_SIGNALFORM = EINSTELLUNGSKATALOG.vorlage("generator.signalform")


def _gleich(soll: float, ist: float) -> bool:
    """Rücklesen gleich Soll (float64 über COM-Double: exakt erwartet, ``abs_tol = 0``)."""
    return math.isclose(soll, ist, rel_tol=REL_TOL_ZURUECKLESEN, abs_tol=0.0)


def _zahl(wert: object) -> float | None:
    return float(wert) if ist_endliche_zahl(wert) else None


@dataclass
class AnregungsZugriff:
    """Anregungsfenster und Generator-Zugriff für den COM-Adapter.

    Parameters
    ----------
    kontext : ProxyKontext
        Gemeinsamer Zustand der Proxys (Betriebsart, Fenster).
    richtlinie : Richtlinie
        Freigabeliste (für ``Dispatch`` der Signalform).
    dispatch : callable
        ``Dispatch(progid)`` der COM-Bindung.
    signalform_progids : mapping
        Signalformname → ProgID (Präfix ``PolyWaveforms.``); leer: Signalform nicht schreibbar.
    """

    kontext: ProxyKontext
    richtlinie: Richtlinie
    dispatch: Callable[[str], object]
    signalform_progids: Mapping[str, str]

    # --- Fenster ------------------------------------------------------------------------

    def oeffne(self, amplitude_max_v: float | None) -> None:
        """Öffnet das Fenster in Phase VORBEREITET (keine Geräteaufrufe)."""
        k = self.kontext
        if not k.messen_erlaubt:
            raise VerweigertFehler(
                "Anregung braucht die Betriebsart Messen", methode="oeffne_anregungsfenster"
            )
        grenze = _zahl(amplitude_max_v)
        if grenze is None or grenze <= 0.0:
            raise VerweigertFehler(
                f"Amplitudengrenze fehlt oder ist ungültig ({amplitude_max_v!r}; Pflichtangabe "
                "ohne Standardwert): Anregung gesperrt",
                methode="oeffne_anregungsfenster",
            )
        if grenze > AMPLITUDE_OBERGRENZE_V:
            raise VerweigertFehler(
                f"Amplitudengrenze {grenze!r} V überschreitet die feste Obergrenze "
                f"{AMPLITUDE_OBERGRENZE_V:g} V: Anregung gesperrt",
                methode="oeffne_anregungsfenster",
            )
        if k.anregung_phase is not None:
            raise VerweigertFehler(
                f"Anregungsfenster ist schon offen (Phase {k.anregung_phase})",
                methode="oeffne_anregungsfenster",
            )
        k.amplitude_max_v = grenze
        k.ausgabe_bereit = False
        k.generator_amplitude_v = k.generator_offset_v = None
        k.anregung_phase = ANREGUNG_VORBEREITET

    def setze_zurueck(self) -> None:
        """Schließt das Fenster ohne Prüfung (nur beim Trennen: das Gerät ist dann weg)."""
        k = self.kontext
        k.anregung_phase = None
        k.start_offen = False
        k.amplitude_max_v = None
        k.ausgabe_bereit = False
        k.generator_amplitude_v = k.generator_offset_v = None

    def schliesse(self, acq: WhitelistProxy, lies_zustand: Callable[[], AcqState]) -> None:
        """Schließt das Fenster; aus AUSGABE nur bei gelesenem ``GeneratorsOn = False``."""
        k = self.kontext
        if k.anregung_phase is None:
            return
        if k.anregung_phase == ANREGUNG_AUSGABE:
            an = acq.GeneratorsOn
            if an is not False:
                raise GeraeteFehler(
                    f"Signalausgabe nicht als aus bestätigt (GeneratorsOn={an!r}): Fenster bleibt "
                    "offen, nur Abschalten und Stop sind erlaubt",
                    methode="schliesse_anregungsfenster",
                )
            zustand = lies_zustand()
            if zustand is not AcqState.STOPPED:
                raise GeraetNichtBereitFehler(
                    f"Messung läuft noch (State {zustand.name}): Fenster bleibt offen",
                    methode="schliesse_anregungsfenster",
                )
            k.eigene_messung_aktiv = False
        self.setze_zurueck()

    def _verlange_phase(self, phase: str, methode: str) -> None:
        aktuell = self.kontext.anregung_phase
        if aktuell != phase:
            raise VerweigertFehler(
                f"{methode}: nur in Phase {phase.upper()} des Anregungsfensters (Phase: {aktuell})",
                methode=methode,
            )

    # --- Generator ----------------------------------------------------------------------

    @staticmethod
    def generator(props: WhitelistProxy, methode: str) -> WhitelistProxy:
        """Liefert Generator 1; mehrere Generatoren sind ein Fehler (Item(1))."""
        if props.HasGeneratorsProperties is not True:
            raise GeraeteFehler(
                "Keine Generator-Eigenschaften (HasGeneratorsProperties)", methode=methode
            )
        sammlung: WhitelistProxy | None = props.GeneratorsProperties
        if sammlung is None:
            raise GeraeteFehler("GeneratorsProperties lieferte nichts", methode=methode)
        anzahl = ganzzahl_oder_none(sammlung.Count)
        if anzahl != 1:
            raise GeraeteFehler(
                f"Anzahl der Generatoren {anzahl!r}: genau ein Generator erwartet (der Adapter "
                "liest und schreibt nur Generator 1)",
                methode=methode,
            )
        gen: WhitelistProxy | None = sammlung.Item(1)
        if gen is None:
            raise GeraeteFehler("Generator Item(1) lieferte nichts", methode=methode)
        return gen

    def schreibe(
        self,
        soll: GeneratorSoll,
        props: WhitelistProxy,
        verlange_gestoppt: Callable[[str], None],
    ) -> None:
        """Schreibt Amplitude, Offset (und optional Einschwingzeit, Signalform), liest zurück.

        Die Ausgabefreigabe (``ausgabe_bereit``) entsteht nur, wenn jeder zurückgelesene Wert
        gleich dem Soll ist und Amplitude plus Betrag des Offsets (Ist-Werte) die Grenze nicht
        überschreiten. Ein Teilzustand nach einem Fehler bleibt ohne Freigabe.
        """
        methode = "schreibe_generator"
        k = self.kontext
        self._verlange_phase(ANREGUNG_VORBEREITET, methode)
        k.ausgabe_bereit = False
        k.generator_amplitude_v = k.generator_offset_v = None  # Paar wird neu geschrieben
        grenze = k.amplitude_max_v
        assert grenze is not None
        amplitude, offset = _zahl(soll.amplitude_v), _zahl(soll.offset_v)
        if amplitude is None or amplitude <= 0.0 or offset is None:
            raise VerweigertFehler(
                f"Amplitude {soll.amplitude_v!r} V / Offset {soll.offset_v!r} V ungültig",
                methode=methode,
            )
        if amplitude + abs(offset) > grenze:
            raise VerweigertFehler(
                f"Amplitude {amplitude!r} V plus |Offset| {abs(offset)!r} V überschreitet die "
                f"Grenze {grenze!r} V",
                methode=methode,
            )
        verlange_gestoppt(methode)
        gen = self.generator(props, methode)
        if soll.aktiv is not None:
            gen.Active = soll.aktiv  # vor den Werten (Katalog: Signalform hängt von Active ab)
        gen.Amplitude = amplitude
        gen.Offset = offset
        if soll.einschwingzeit_s is not None:
            gen.SteadyStateTime = float(soll.einschwingzeit_s)
        if soll.signalform is not None:
            self._schreibe_signalform(gen, soll.signalform)
        lesung = self.lies_generator_props(props, None)
        self._vergleiche(soll, amplitude, offset, lesung)
        ist_a, ist_o = lesung.amplitude_v, lesung.offset_v
        assert ist_a is not None and ist_o is not None
        if ist_a + abs(ist_o) > grenze:  # zurückgelesene Werte, nicht der Sollwert
            raise VerweigertFehler(
                f"Zurückgelesen: Amplitude {ist_a!r} V plus |Offset| {abs(ist_o)!r} V "
                f"überschreitet die Grenze {grenze!r} V",
                methode=methode,
            )
        k.ausgabe_bereit = True

    def _schreibe_signalform(self, gen: WhitelistProxy, name: str) -> None:
        progid = self.signalform_progids.get(name)
        if progid is None:
            raise GeraeteFehler(
                f"Für die Signalform {name} ist keine ProgID konfiguriert (signalform_progids; "
                "am Gerät ungeprüft, O15 V6): Signalform nicht schreibbar",
                methode="Generator.Waveform",
            )
        neu = oeffne(progid, self.dispatch, self.richtlinie, self.kontext)
        gen.Waveform = neu

    @staticmethod
    def _vergleiche(
        soll: GeneratorSoll, amplitude: float, offset: float, lesung: GeneratorLesung
    ) -> None:
        for schluessel, sollwert, ist in (
            ("generator.amplitude_v", amplitude, lesung.amplitude_v),
            ("generator.offset_v", offset, lesung.offset_v),
            ("generator.einschwingzeit_s", soll.einschwingzeit_s, lesung.einschwingzeit_s),
        ):
            if sollwert is None:
                continue
            if ist is None:
                grund = lesung.nicht_lesbar.get(schluessel, "nicht lesbar")
                raise GeraeteFehler(
                    f"{schluessel}: Rücklesen nicht möglich ({grund}); keine Ausgabefreigabe",
                    methode="schreibe_generator",
                )
            if not _gleich(float(sollwert), ist):
                raise AbweichungFehler(schluessel, float(sollwert), ist)
        if soll.signalform is not None and lesung.signalform != soll.signalform:
            raise AbweichungFehler("generator.signalform", soll.signalform, str(lesung.signalform))
        if soll.aktiv is not None and lesung.aktiv is not soll.aktiv:
            raise AbweichungFehler("generator.aktiv", str(soll.aktiv), str(lesung.aktiv))

    def lies_generator_props(
        self, props: WhitelistProxy, acq: WhitelistProxy | None
    ) -> GeneratorLesung:
        """Liest den Generatorzustand feldweise tolerant (COM-Fehler werden zum Grund-Text)."""
        grund: dict[str, str] = {}
        werte: dict[str, object] = {}

        def lese(feld: str, ausdruck: Callable[[], object]) -> None:
            try:
                werte[feld] = ausdruck()
            except ComFehler as exc:
                grund[feld] = f"COM-Fehler beim Lesen: {exc.text}"
            except PermissionError as exc:
                grund[feld] = f"nicht freigegeben: {exc}"

        anzahl: int | None = None
        gen: WhitelistProxy | None = None
        try:
            if props.HasGeneratorsProperties is True:
                sammlung: WhitelistProxy | None = props.GeneratorsProperties
                if sammlung is not None:
                    anzahl = ganzzahl_oder_none(sammlung.Count)
                    if anzahl == 1:
                        gen = sammlung.Item(1)
        except ComFehler as exc:
            grund["generator"] = f"COM-Fehler beim Lesen: {exc.text}"
        if gen is None and "generator" not in grund:
            grund["generator"] = f"Generator 1 nicht verfügbar (Anzahl {anzahl!r})"
        if acq is not None:
            lese("signalausgabe_ein", lambda: acq.GeneratorsOn)
        if gen is not None:
            lese("aktiv", lambda: gen.Active)
            lese("amplitude_v", lambda: gen.Amplitude)
            lese("offset_v", lambda: gen.Offset)
            lese("einschwingzeit_s", lambda: gen.SteadyStateTime)
            lese("signalform", lambda: self._signalform_name(gen))
        for feld in ("amplitude_v", "offset_v", "einschwingzeit_s"):
            if feld in werte and _zahl(werte[feld]) is None:
                grund[feld] = f"Wert {werte.pop(feld)!r} nicht verwendbar (keine endliche Zahl)"
        for feld in ("signalausgabe_ein", "aktiv"):
            if feld in werte and not isinstance(werte[feld], bool):
                grund[feld] = f"Wert {werte.pop(feld)!r} ist kein Wahrheitswert"
        form = werte.get("signalform")
        return GeneratorLesung(
            signalausgabe_ein=_bool(werte.get("signalausgabe_ein")),
            aktiv=_bool(werte.get("aktiv")),
            amplitude_v=_zahl(werte.get("amplitude_v")),
            offset_v=_zahl(werte.get("offset_v")),
            einschwingzeit_s=_zahl(werte.get("einschwingzeit_s")),
            signalform=form if isinstance(form, str) else None,
            anzahl=anzahl,
            nicht_lesbar={_schluessel(k): v for k, v in grund.items()},
        )

    @staticmethod
    def _signalform_name(gen: WhitelistProxy) -> str | None:
        form: WhitelistProxy | None = gen.Waveform
        if form is None:
            return None
        roh = ganzzahl_oder_none(form.Type)
        return None if roh is None else _SIGNALFORM.enum_name(roh)

    # --- Ausgabe ------------------------------------------------------------------------

    def schalte(self, acq: WhitelistProxy, an: bool) -> None:
        """Schreibt ``GeneratorsOn``; ``True`` setzt die Phase **vor** dem Schreiben auf AUSGABE."""
        k = self.kontext
        methode = "schalte_signalausgabe"
        if not an:
            if k.anregung_phase is None:
                raise VerweigertFehler(
                    "Abschalten nur im Anregungsfenster (fremde Ausgabe wird nie angefasst)",
                    methode=methode,
                )
            acq.GeneratorsOn = False
            return
        self._verlange_phase(ANREGUNG_VORBEREITET, methode)
        if not k.ausgabe_bereit or k.amplitude_max_v is None:
            raise VerweigertFehler(
                "Ausgabe nicht freigegeben (Parameter nicht zurückgelesen und gleich Soll)",
                methode=methode,
            )
        k.anregung_phase = ANREGUNG_AUSGABE  # ab hier ist der Ausgabezustand unklar
        try:
            acq.GeneratorsOn = True
        except PermissionError:
            k.anregung_phase = ANREGUNG_VORBEREITET  # Richtlinie lehnte ab: nichts wurde gesendet
            raise

    def starte(self, acq: WhitelistProxy, verlange_gestoppt: Callable[[str], None]) -> None:
        """``Start(Continuous)``; Zustand gestoppt wird unmittelbar davor gelesen."""
        methode = "starte_dauermessung"
        k = self.kontext
        try:
            self._verlange_phase(ANREGUNG_AUSGABE, methode)
            verlange_gestoppt(methode)
        except GeraeteFehler as exc:
            exc.vor_start = True
            raise
        k.start_offen = True  # vor dem Aufruf: Auch nach einem Fehler kann die Messung anlaufen
        try:
            acq.Start(int(AcqStartMode.CONTINUOUS))
        except PermissionError:
            k.start_offen = False  # Richtlinie lehnte ab: nichts wurde gesendet
            raise

    def stoppe(self, acq: WhitelistProxy, lies_zustand: Callable[[], AcqState]) -> bool:
        """``Stop`` an die eigene Dauermessung; ``False``, wenn keine läuft.

        Ist nach ``Start`` noch kein aktiver Zustand gelesen worden, wird ``Stop`` auch bei
        ``Stopped`` gesendet: Die Messung könnte erst danach anlaufen.
        """
        k = self.kontext
        if k.anregung_phase is None or not k.eigene_messung_aktiv or not k.messen_erlaubt:
            return False
        if lies_zustand() is not AcqState.STOPPED:
            k.start_offen = False
        elif not k.start_offen:
            return False  # Flag bleibt bis zum Schließen des Fensters (Start könnte nachlaufen)
        acq.Stop()
        return True


def _bool(wert: object) -> bool | None:
    return wert if isinstance(wert, bool) else None


_SCHLUESSEL = {
    "signalausgabe_ein": "generator.signalausgabe_ein",
    "aktiv": "generator.aktiv",
    "amplitude_v": "generator.amplitude_v",
    "offset_v": "generator.offset_v",
    "einschwingzeit_s": "generator.einschwingzeit_s",
    "signalform": "generator.signalform",
}


def _schluessel(feld: str) -> str:
    return _SCHLUESSEL.get(feld, feld)
