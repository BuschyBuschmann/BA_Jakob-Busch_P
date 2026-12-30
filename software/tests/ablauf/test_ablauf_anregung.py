"""PL-090 M8: Zustandsmaschine der Anregung und gehärteter Stoppweg (ADR-035), gegen den Simulator.

Jede Ablehnung geschieht ohne Geräteaufruf; jeder Austrittsweg schaltet ``GeneratorsOn`` ab.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pytest

from ldv_automation.ablauf.anregung import (
    CODE_AMPLITUDE_MAX,
    CODE_AUFTRAG,
    CODE_FEHLERZUSTAND,
    CODE_GENERATOR_AN,
    CODE_SPERRE,
    CODE_UEBER_GRENZE,
    Anregung,
    AnregungGesperrt,
    AnregungsAuftrag,
    AnregungsFehler,
    AnregungsZustand,
)
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import (
    AbweichungFehler,
    GeneratorLesung,
    GeraeteFehler,
    GeraeteZustand,
    ZeitlimitFehler,
)
from ldv_automation.geraet.simulator import (
    DauerStopWirkungslos,
    DrehbuchEreignis,
    GeneratorBleibtAn,
    GeneratorFehler,
    HaengenderAufruf,
    LangsamerAufruf,
    Simulator,
    SimulatorKonfiguration,
    StartOhneWirkung,
)

GRENZE_V = 2.0


class _Aufbau:
    def __init__(self, drehbuch: tuple[DrehbuchEreignis, ...] = (), **kw: object) -> None:
        self.uhr = Testuhr()
        self.alarme: list[str] = []
        konf = SimulatorKonfiguration(
            generatoren_an=kw.get("generatoren_an", False),  # type: ignore[arg-type]
            stop_schaltet_generator_ab=bool(kw.get("stop_schaltet_generator_ab", False)),
        )
        self.sim = Simulator(
            self.uhr.monotonic, konfiguration=konf, drehbuch=drehbuch, schlafen=self.uhr.sleep
        )
        self.sim.verbinde()
        self.sim.setze_messfreigabe(True)
        self.a = Anregung(
            self.sim,
            uhr=self.uhr,
            amplitude_max_v=kw.get("grenze", GRENZE_V),  # type: ignore[arg-type]
            sperre_gehalten=kw.get("sperre", lambda: True),  # type: ignore[arg-type]
            alarm=self.alarme.append,
        )

    def geraeteaufrufe(self) -> int:
        return len(self.sim.aufrufe)


def _zustand(a: _Aufbau) -> AnregungsZustand:
    return a.a.zustand


def _auftrag(**kw: float) -> AnregungsAuftrag:
    return AnregungsAuftrag(
        amplitude_v=kw.get("amplitude_v", 1.0), offset_v=kw.get("offset_v", 0.0)
    )


def _gesperrt(a: _Aufbau, code: str, auftrag: AnregungsAuftrag | None = None) -> None:
    vorher = a.geraeteaufrufe()
    with pytest.raises(AnregungGesperrt) as ei:
        a.a.starte(auftrag or _auftrag())
    assert ei.value.code == code
    assert a.geraeteaufrufe() == vorher, "Ablehnung darf keinen Geräteaufruf auslösen"
    assert a.a.zustand is AnregungsZustand.AUS
    assert a.sim.anregung_phase is None


# --- Normalpfad ---------------------------------------------------------------------------


def test_normalpfad_aus_vorbereitet_ausgabe_aus() -> None:
    a = _Aufbau(stop_schaltet_generator_ab=False)
    e = a.a.starte(_auftrag(amplitude_v=1.0, offset_v=0.5))
    assert a.a.zustand is AnregungsZustand.AUSGABE
    assert a.sim.anregung_phase == "ausgabe"
    assert (e.amplitude_v, e.offset_v) == (1.0, 0.5)
    assert e.signalausgabe_ein is True
    assert a.a.pruefe_laeuft()
    s = a.a.stoppe()
    assert s.ok and s.stop_gesendet and s.generator_aus_gelesen is True and s.gestoppt is True
    assert _zustand(a) is AnregungsZustand.AUS
    assert a.sim.anregung_phase is None
    assert a.sim.lies_generator().signalausgabe_ein is False


def test_stoppe_ist_idempotent_und_ohne_ausgabe_harmlos() -> None:
    a = _Aufbau()
    assert a.a.stoppe().ok
    a.a.starte(_auftrag())
    assert a.a.stoppe().ok
    assert a.a.stoppe().ok
    assert a.a.zustand is AnregungsZustand.AUS


def test_fenster_stoppt_bei_normalem_ende_und_bei_ausnahme() -> None:
    a = _Aufbau()
    with a.a.fenster(_auftrag()):
        assert a.a.zustand is AnregungsZustand.AUSGABE
    assert _zustand(a) is AnregungsZustand.AUS
    assert a.sim.lies_generator().signalausgabe_ein is False
    with pytest.raises(ValueError, match="boom"), a.a.fenster(_auftrag()):
        raise ValueError("boom")
    assert _zustand(a) is AnregungsZustand.AUS
    assert a.sim.lies_generator().signalausgabe_ein is False
    assert a.sim.anregung_phase is None


def test_fenster_stoppt_bei_keyboardinterrupt() -> None:
    a = _Aufbau()
    with pytest.raises(KeyboardInterrupt), a.a.fenster(_auftrag()):
        raise KeyboardInterrupt
    assert a.a.zustand is AnregungsZustand.AUS
    assert a.sim.lies_generator().signalausgabe_ein is False


# --- Sperren: jede Ablehnung ohne Geräteaufruf --------------------------------------------------


def test_ohne_amplitudengrenze_gesperrt() -> None:
    _gesperrt(_Aufbau(grenze=None), CODE_AMPLITUDE_MAX)


def test_git_stand_ist_keine_sperre_mehr() -> None:
    """SPERR-UMB-1 (S-04): Die Zustandsmaschine kennt keinen Git-Stand (kein Parameter)."""
    with pytest.raises(TypeError):
        Anregung(  # type: ignore[call-arg]
            Simulator(Testuhr().monotonic), uhr=Testuhr(), amplitude_max_v=1.0, git_dirty=True
        )


def test_betriebssperre_nicht_gehalten_sperrt() -> None:
    _gesperrt(_Aufbau(sperre=lambda: False), CODE_SPERRE)


def test_ohne_sperrenangabe_gesperrt_fail_closed() -> None:
    _gesperrt(_Aufbau(sperre=None), CODE_SPERRE)


def test_laser_und_messpunkt_sperren_nicht_und_werden_nie_angefasst_s41() -> None:
    """S-41: keine Laserprüfung; die Software setzt weder Laser noch Messpunkt."""
    a = _Aufbau()
    a.a.starte(_auftrag())
    a.a.stoppe()
    assert not [n for n in a.sim.aufgerufene_methoden() if "laser" in n or "messpunkt" in n]
    with pytest.raises(TypeError):
        Anregung(a.sim, uhr=a.uhr, amplitude_max_v=1.0, punkt_laser_pruefung=lambda: None)  # type: ignore[call-arg]


def test_betriebssperre_gehalten_erlaubt() -> None:
    a = _Aufbau(sperre=lambda: True)
    a.a.starte(_auftrag())
    assert a.a.stoppe().ok


@pytest.mark.parametrize(
    ("auftrag", "code"),
    [
        (_auftrag(amplitude_v=2.5), CODE_UEBER_GRENZE),
        (_auftrag(amplitude_v=1.5, offset_v=-0.6), CODE_UEBER_GRENZE),
        (_auftrag(amplitude_v=0.0), CODE_AUFTRAG),
        (_auftrag(amplitude_v=-1.0), CODE_AUFTRAG),
        (_auftrag(amplitude_v=float("nan")), CODE_AUFTRAG),
        (_auftrag(amplitude_v=float("inf")), CODE_AUFTRAG),
        (_auftrag(amplitude_v=1.0, offset_v=float("nan")), CODE_AUFTRAG),
        (_auftrag(amplitude_v=10**400), CODE_AUFTRAG),
    ],
)
def test_auftrag_ausserhalb_der_grenze_abgelehnt(auftrag: AnregungsAuftrag, code: str) -> None:
    _gesperrt(_Aufbau(), code, auftrag)


def test_grenze_exakt_erlaubt() -> None:
    a = _Aufbau()
    a.a.starte(_auftrag(amplitude_v=1.5, offset_v=0.5))
    assert a.a.stoppe().ok


def test_fremde_ausgabe_wird_nicht_angefasst() -> None:
    a = _Aufbau(generatoren_an=True)
    vorher = a.geraeteaufrufe()
    with pytest.raises(AnregungGesperrt) as ei:
        a.a.starte(_auftrag())
    assert ei.value.code == CODE_GENERATOR_AN
    assert "schalte_signalausgabe" not in a.sim.aufgerufene_methoden()[vorher:]
    assert a.sim.lies_generator().signalausgabe_ein is True
    assert a.a.zustand is AnregungsZustand.AUS
    assert a.sim.anregung_phase is None


def test_generator_zustand_unbekannt_wird_nicht_angefasst() -> None:
    """``GeneratorsOn`` nicht lesbar (``None``) ist wie "an": fail-closed."""
    a = _Aufbau(generatoren_an=None)
    with pytest.raises(AnregungGesperrt) as ei:
        a.a.starte(_auftrag())
    assert ei.value.code == CODE_GENERATOR_AN
    assert "schalte_signalausgabe" not in a.sim.aufgerufene_methoden()


# --- Fehlerpfade -------------------------------------------------------------------------------


def _generator_aus(a: _Aufbau) -> bool:
    return a.sim.lies_generator().signalausgabe_ein is False


def test_start_ohne_wirkung_stoppt_und_schaltet_ab() -> None:
    """Die Dauermessung könnte noch anlaufen: Alarm, Fenster offen; erneutes Stoppen klärt."""
    a = _Aufbau(drehbuch=(StartOhneWirkung(vorgang=-1),))
    with pytest.raises(AnregungsFehler, match="ohne Wirkung"):
        a.a.starte(_auftrag())
    assert _generator_aus(a) and a.alarme
    assert a.a.zustand is AnregungsZustand.FEHLER and a.sim.anregung_phase == "ausgabe"
    beginn_s = a.uhr.monotonic()
    stopp = a.a.stoppe()  # noch einmal die ganze Startfrist (5 s) gestoppt gesehen
    assert stopp.ok and a.uhr.monotonic() - beginn_s >= 5.0
    assert not a.a._fenster_versucht and a.sim.anregung_phase is None


def test_dauer_stop_wirkungslos_fehlerzustand_alarm_und_neustart_gesperrt() -> None:
    a = _Aufbau(drehbuch=(DauerStopWirkungslos(vorgang=-1),))
    a.a.starte(_auftrag())
    with pytest.raises(AnregungsFehler):
        a.a.stoppe()
    assert a.a.zustand is AnregungsZustand.FEHLER
    assert _generator_aus(a), "Generator wird auch bei wirkungslosem Stop abgeschaltet"
    assert a.alarme, "Alarmmeldung (R-025) fehlt"
    _gesperrt_neustart(a)


def _gesperrt_neustart(a: _Aufbau) -> None:
    vorher = a.geraeteaufrufe()
    with pytest.raises(AnregungGesperrt) as ei:
        a.a.starte(_auftrag())
    assert ei.value.code == CODE_FEHLERZUSTAND
    assert a.geraeteaufrufe() == vorher
    assert a.a.zustand is AnregungsZustand.FEHLER


def test_generator_bleibt_an_fehlerzustand_und_alarm() -> None:
    a = _Aufbau(drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    a.a.starte(_auftrag())
    with pytest.raises(AnregungsFehler) as ei:
        a.a.stoppe()
    assert ei.value.alarm
    assert a.a.zustand is AnregungsZustand.FEHLER
    assert a.alarme
    assert a.sim.anregung_phase == "ausgabe", "Fenster bleibt offen (nur Abschalten und Stop)"
    _gesperrt_neustart(a)


def test_generatorfehler_einmal_zweiter_versuch_heilt() -> None:
    a = _Aufbau(
        drehbuch=(GeneratorFehler(vorgang=-1, methode="schalte_signalausgabe", haeufigkeit=1),)
    )
    # Das Einschalten scheitert einmalig: Start misslingt laut, der Stoppweg läuft trotzdem.
    with pytest.raises(GeraeteFehler):
        a.a.starte(_auftrag())
    assert _generator_aus(a)
    assert a.a.zustand is AnregungsZustand.AUS


def test_generatorfehler_beim_abschalten_einmal_wird_wiederholt() -> None:
    """Das erste ``GeneratorsOn = False`` scheitert, der zweite Versuch heilt (nur Warnung)."""
    a = _Aufbau()
    a.a.starte(_auftrag())
    a.sim._drehbuch = (GeneratorFehler(vorgang=-1, methode="schalte_signalausgabe", haeufigkeit=1),)
    s = a.a.stoppe()
    assert s.ok
    assert s.warnungen
    assert _generator_aus(a)


def test_stoppe_nach_fehlerzustand_erfolgreich_hebt_sperre_auf() -> None:
    a = _Aufbau(drehbuch=(DauerStopWirkungslos(vorgang=-1),))
    a.a.starte(_auftrag())
    with pytest.raises(AnregungsFehler):
        a.a.stoppe()
    a.sim._drehbuch = ()
    s = a.a.stoppe()
    assert s.ok
    assert a.a.zustand is AnregungsZustand.AUS
    a.a.starte(_auftrag())
    assert a.a.stoppe().ok


# --- Zeitlimit wird nie verschluckt ---------------------------------------------------------------


def test_zeitlimit_beim_stop_wird_weitergereicht_und_generator_trotzdem_abgeschaltet() -> None:
    a = _Aufbau(
        drehbuch=(HaengenderAufruf(vorgang=-1, methode="stoppe_anregung", max_echtzeit_s=0.05),)
    )
    a.a.starte(_auftrag())
    with pytest.raises(ZeitlimitFehler):
        a.a.stoppe()
    assert _generator_aus(a), "Generator muss trotz Zeitlimit beim Stop abgeschaltet werden"


def test_zeitlimit_im_fenster_wird_weitergereicht() -> None:
    a = _Aufbau(
        drehbuch=(HaengenderAufruf(vorgang=-1, methode="stoppe_anregung", max_echtzeit_s=0.05),)
    )
    with pytest.raises(ZeitlimitFehler), a.a.fenster(_auftrag()):
        pass
    assert _generator_aus(a)


def test_langsamer_aufruf_kein_fehler() -> None:
    a = _Aufbau(drehbuch=(LangsamerAufruf(vorgang=-1, methode="stoppe_anregung", dauer_s=3.0),))
    a.a.starte(_auftrag())
    assert a.a.stoppe().ok


# --- Fenster nur im Anregungsablauf -------------------------------------------------------


def test_ohne_start_bleibt_generator_unberuehrt_im_leerlauf() -> None:
    a = _Aufbau()
    assert a.sim.anregung_phase is None
    assert not any(
        n in ("schreibe_generator", "schalte_signalausgabe", "starte_dauermessung")
        for n in a.sim.aufgerufene_methoden()
    )


def test_konstruktor_prueft_schnittstelle_und_fristen() -> None:
    uhr = Testuhr()
    with pytest.raises(TypeError):
        Anregung(object(), uhr=uhr, amplitude_max_v=1.0)  # type: ignore[arg-type]
    sim = Simulator(uhr.monotonic)
    for kw in ({"stop_frist_s": 0.0}, {"poll_s": float("nan")}, {"start_frist_s": -1.0}):
        with pytest.raises(ValueError):
            Anregung(sim, uhr=uhr, amplitude_max_v=1.0, **kw)  # type: ignore[arg-type]


# --- Rücklesen weicht ab -----------------------------


class _AbweichendesRuecklesen(Simulator):
    """Gerät, das beim Lesen andere Amplitude/Offset meldet (z. B. Offset still geändert)."""

    def __init__(self, uhr: Testuhr, *, amplitude: float | None, offset: float | None) -> None:
        super().__init__(uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False))
        self.amp, self.off = amplitude, offset

    def lies_generator(self) -> GeneratorLesung:
        ist = super().lies_generator()
        if self.anregung_phase is None:
            return ist
        return replace(
            ist,
            amplitude_v=self.amp if self.amp is not None else ist.amplitude_v,
            offset_v=self.off if self.off is not None else ist.offset_v,
        )


@pytest.mark.parametrize(
    ("amp", "off"),
    [(1.1, None), (None, 0.4), (1.5, 0.6)],  # Amplitude, Offset, Summe über Grenze 2.0
)
def test_ruecklesen_abweichung_startet_nicht_und_generator_bleibt_aus(
    amp: float | None, off: float | None
) -> None:
    uhr = Testuhr()
    sim = _AbweichendesRuecklesen(uhr, amplitude=amp, offset=off)
    sim.verbinde()
    sim.setze_messfreigabe(True)
    a = Anregung(
        sim,
        uhr=uhr,
        amplitude_max_v=GRENZE_V,
        sperre_gehalten=lambda: True,
    )
    with pytest.raises((AnregungsFehler, AnregungGesperrt, AbweichungFehler)):
        a.starte(_auftrag(amplitude_v=1.0, offset_v=0.0))
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()
    assert sim.anregung_phase is None
    assert sim.lies_generator().signalausgabe_ein is False
    assert a.zustand is AnregungsZustand.AUS


def test_ruecklesen_summe_ueber_grenze_am_istwert_blockiert_einschalten() -> None:
    """Soll innerhalb der Grenze, Ist-Offset (still geändert) lässt die Summe überschreiten."""
    uhr = Testuhr()
    sim = _AbweichendesRuecklesen(uhr, amplitude=None, offset=1.5)
    sim.verbinde()
    sim.setze_messfreigabe(True)
    a = Anregung(
        sim,
        uhr=uhr,
        amplitude_max_v=GRENZE_V,
        sperre_gehalten=lambda: True,
    )
    with pytest.raises((AnregungsFehler, AbweichungFehler)):
        a.starte(_auftrag(amplitude_v=1.0, offset_v=0.0))
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()
    assert sim.lies_generator().signalausgabe_ein is False


# --- Ausnahme im Block plus gescheiterter Stoppweg: nichts wird verschluckt ----------------------


def test_fenster_ausnahme_und_zeitlimit_im_stoppweg_zeitlimit_hat_vorrang() -> None:
    a = _Aufbau(
        drehbuch=(HaengenderAufruf(vorgang=-1, methode="stoppe_anregung", max_echtzeit_s=0.05),)
    )
    with pytest.raises(ZeitlimitFehler) as ei, a.a.fenster(_auftrag()):
        raise ValueError("Fehler im Block")
    assert any("ValueError" in n for n in ei.value.__notes__), "Ursache fehlt als Notiz"
    assert _generator_aus(a)


def test_fenster_ausnahme_und_unvollstaendiger_stoppweg_wird_alarm_fehler() -> None:
    a = _Aufbau(drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    with pytest.raises(AnregungsFehler) as ei, a.a.fenster(_auftrag()):
        raise ValueError("Fehler im Block")
    assert ei.value.alarm and "Fehler im Block" in ei.value.text
    assert isinstance(ei.value.__cause__, ValueError)
    assert _zustand(a) is AnregungsZustand.FEHLER
    assert a.alarme


def test_fenster_keyboardinterrupt_und_unvollstaendiger_stoppweg_bleibt_interrupt_mit_notiz() -> (
    None
):
    a = _Aufbau(drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    with pytest.raises(KeyboardInterrupt) as ei, a.a.fenster(_auftrag()):
        raise KeyboardInterrupt
    assert any("Stoppweg unvollständig" in n for n in ei.value.__notes__)
    assert _zustand(a) is AnregungsZustand.FEHLER


# --- K-M8: Unterbrechung im Stoppweg, Generator nach dem Schreiben an ------------------------


class _UhrMitHaken(Testuhr):
    """Testuhr, deren ``sleep`` einen Haken ausführt (z. B. ``KeyboardInterrupt`` auslösen)."""

    __test__ = False

    def __init__(self) -> None:
        super().__init__()
        self.haken: Callable[[], None] | None = None

    def sleep(self, dauer_s: float) -> None:
        if self.haken is not None:
            haken, self.haken = self.haken, None
            haken()
        super().sleep(dauer_s)


def _unterbrechung() -> None:
    raise KeyboardInterrupt


def _aufbau_mit_haken(drehbuch: tuple[DrehbuchEreignis, ...]) -> tuple[_Aufbau, _UhrMitHaken]:
    uhr = _UhrMitHaken()
    a = _Aufbau(drehbuch=drehbuch)
    a.uhr = uhr
    a.sim = Simulator(
        uhr.monotonic,
        konfiguration=SimulatorKonfiguration(generatoren_an=False),
        drehbuch=drehbuch,
        schlafen=uhr.sleep,
    )
    a.sim.verbinde()
    a.sim.setze_messfreigabe(True)
    a.a = Anregung(
        a.sim,
        uhr=uhr,
        amplitude_max_v=GRENZE_V,
        sperre_gehalten=lambda: True,
        alarm=a.alarme.append,
    )
    return a, uhr


def test_blocker_unterbrechung_im_stopppolling_schaltet_generator_trotzdem_ab() -> None:
    """KeyboardInterrupt im Warten auf GESTOPPT: GeneratorsOn=False wird trotzdem versucht und
    gelesen; Stop greift nicht, also FEHLER mit Alarm; die Unterbrechung wird weitergereicht."""
    a, uhr = _aufbau_mit_haken((DauerStopWirkungslos(vorgang=-1),))
    a.a.starte(_auftrag())
    uhr.haken = _unterbrechung
    with pytest.raises(KeyboardInterrupt):
        a.a.stoppe()
    assert _generator_aus(a), "Generator muss trotz Unterbrechung abgeschaltet sein"
    assert _zustand(a) is AnregungsZustand.FEHLER
    assert a.alarme
    _gesperrt_neustart(a)


def test_blocker_unterbrechung_im_polling_aber_gerät_gestoppt_ergibt_aus_ohne_alarm() -> None:
    a, uhr = _aufbau_mit_haken((DauerStopWirkungslos(vorgang=-1),))
    a.a.starte(_auftrag())

    def haken() -> None:
        a.sim._dauer = False  # Messung endet jetzt von selbst
        raise KeyboardInterrupt

    uhr.haken = haken
    with pytest.raises(KeyboardInterrupt):
        a.a.stoppe()
    assert _generator_aus(a)
    assert _zustand(a) is AnregungsZustand.AUS
    assert a.sim.anregung_phase is None
    assert not a.alarme


def test_blocker_unterbrechung_im_fenster_und_polling_stoppweg() -> None:
    a, uhr = _aufbau_mit_haken((DauerStopWirkungslos(vorgang=-1),))
    with pytest.raises(KeyboardInterrupt), a.a.fenster(_auftrag()):
        uhr.haken = _unterbrechung
        raise ValueError("Fehler im Block")
    assert _generator_aus(a)
    assert _zustand(a) is AnregungsZustand.FEHLER


class _ZustandNachAbschalten(Simulator):
    """Meldet nach ``GeneratorsOn = False`` eine laufende Messung (Gerät nicht mehr gestoppt)."""

    abgeschaltet = False

    def schalte_signalausgabe(self, an: bool) -> None:
        super().schalte_signalausgabe(an)
        if not an:
            self.abgeschaltet = True

    def zustand(self) -> GeraeteZustand:
        return GeraeteZustand.BESCHAEFTIGT if self.abgeschaltet else super().zustand()


def _mit_sim(sim: Simulator, uhr: Testuhr) -> _Aufbau:
    a = _Aufbau()
    a.uhr = uhr
    a.sim = sim
    sim.verbinde()
    sim.setze_messfreigabe(True)
    a.a = Anregung(
        sim,
        uhr=uhr,
        amplitude_max_v=GRENZE_V,
        sperre_gehalten=lambda: True,
        alarm=a.alarme.append,
    )
    return a


def test_neupruefung_weiter_gestoppt_nach_dem_abschalten() -> None:
    uhr = Testuhr()
    sim = _ZustandNachAbschalten(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    a = _mit_sim(sim, uhr)
    a.a.starte(_auftrag())
    with pytest.raises(AnregungsFehler, match="nicht"):
        a.a.stoppe()
    assert _zustand(a) is AnregungsZustand.FEHLER
    assert a.alarme


class _BeschaeftigtNachSchreiben(Simulator):
    """Nach ``schreibe_generator`` meldet das Gerät eine fremde Aktivität."""

    beschaeftigt = False

    def schreibe_generator(self, soll: object) -> None:
        super().schreibe_generator(soll)  # type: ignore[arg-type]
        self.beschaeftigt = True

    def zustand(self) -> GeraeteZustand:
        return GeraeteZustand.BESCHAEFTIGT if self.beschaeftigt else super().zustand()


def test_vor_der_ausgabe_nicht_mehr_gestoppt_startet_nicht() -> None:
    uhr = Testuhr()
    sim = _BeschaeftigtNachSchreiben(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    a = _mit_sim(sim, uhr)
    with pytest.raises(AnregungsFehler, match="vor der Ausgabe"):
        a.a.starte(_auftrag())
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()


class _GeneratorAnNachSchreiben(Simulator):
    """``schreibe_generator`` lässt ``GeneratorsOn`` an (True) oder unbekannt (None)."""

    wert: bool | None = True

    def schreibe_generator(self, soll: object) -> None:
        super().schreibe_generator(soll)  # type: ignore[arg-type]
        self._modell.werte["generator.signalausgabe_ein"] = self.wert  # type: ignore[assignment]


@pytest.mark.parametrize("wert", [True, None])
def test_major_generator_nach_dem_schreiben_an_wird_abgeschaltet_und_bestaetigt(
    wert: bool | None,
) -> None:
    uhr = Testuhr()
    sim = _GeneratorAnNachSchreiben(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    sim.wert = wert
    a = _mit_sim(sim, uhr)
    with pytest.raises(AnregungsFehler):
        a.a.starte(_auftrag())
    assert "schalte_signalausgabe" in sim.aufgerufene_methoden(), "Abschalten muss versucht werden"
    assert sim.lies_generator().signalausgabe_ein is False
    assert _zustand(a) is AnregungsZustand.AUS
    assert sim.anregung_phase is None
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()


def test_major_generator_nach_dem_schreiben_an_und_abschalten_scheitert_fehler_mit_alarm() -> None:
    uhr = Testuhr()
    sim = _GeneratorAnNachSchreiben(
        uhr.monotonic,
        konfiguration=SimulatorKonfiguration(generatoren_an=False),
        drehbuch=(GeneratorBleibtAn(vorgang=-1),),
    )
    a = _mit_sim(sim, uhr)
    with pytest.raises(AnregungsFehler) as ei:
        a.a.starte(_auftrag())
    assert ei.value.alarm
    assert _zustand(a) is AnregungsZustand.FEHLER
    assert a.alarme
    assert sim.anregung_phase is not None, "Fenster bleibt offen (nur Abschalten und Stop)"
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()
    _gesperrt_neustart(a)


class _LesenScheitertNachSchreiben(Simulator):
    schreibe_fertig = False

    def schreibe_generator(self, soll: object) -> None:
        super().schreibe_generator(soll)  # type: ignore[arg-type]
        self.schreibe_fertig = True

    def lies_generator(self) -> GeneratorLesung:
        if self.schreibe_fertig and self.anregung_phase == "vorbereitet" and not self.einmal:
            self.einmal = True
            raise GeraeteFehler("Lesen scheitert")
        return super().lies_generator()

    einmal = False


def test_major_lesen_nach_dem_schreiben_scheitert_generator_wird_abgeschaltet() -> None:
    uhr = Testuhr()
    sim = _LesenScheitertNachSchreiben(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    a = _mit_sim(sim, uhr)
    with pytest.raises(GeraeteFehler):
        a.a.starte(_auftrag())
    assert "schalte_signalausgabe" in sim.aufgerufene_methoden()
    # Abschalten nicht nur versucht, sondern zurückgelesen; es wurde nie etwas ausgegeben
    assert sim.lies_generator().signalausgabe_ein is False
    assert sim.anregung_phase is None
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()
    assert _zustand(a) is AnregungsZustand.AUS


# --- K-M8b: gescheiterter Schreibaufruf lässt den Generatorzustand unklar --------------------


class _SchreibtDannScheitert(Simulator):
    """``schreibe_generator`` schaltet den Generator an und scheitert dann (``wirf``)."""

    wirf: Callable[[], BaseException] = lambda: ZeitlimitFehler("hängt")

    def schreibe_generator(self, soll: object) -> None:
        self._modell.werte["generator.signalausgabe_ein"] = True
        raise self.wirf()


_URSACHEN: list[tuple[str, Callable[[], BaseException]]] = [
    ("zeitlimit", lambda: ZeitlimitFehler("hängt")),
    ("abweichung", lambda: AbweichungFehler("generator.offset_v", 5.0, 2.0)),
    ("interrupt", lambda: KeyboardInterrupt()),
]


def _sim_schreibfehler(
    wirf: Callable[[], BaseException], drehbuch: tuple[DrehbuchEreignis, ...] = ()
) -> tuple[_Aufbau, _SchreibtDannScheitert]:
    uhr = Testuhr()
    sim = _SchreibtDannScheitert(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False), drehbuch=drehbuch
    )
    sim.wirf = wirf
    return _mit_sim(sim, uhr), sim


@pytest.mark.parametrize(("name", "wirf"), _URSACHEN, ids=[n for n, _ in _URSACHEN])
def test_majorb_schreibaufruf_scheitert_generator_wird_abgeschaltet_und_ursache_weitergereicht(
    name: str, wirf: Callable[[], BaseException]
) -> None:
    a, sim = _sim_schreibfehler(wirf)
    erwartet = type(wirf())
    with pytest.raises(erwartet):
        a.a.starte(_auftrag())
    assert "schalte_signalausgabe" in sim.aufgerufene_methoden(), "Abschalten muss versucht werden"
    assert sim.lies_generator().signalausgabe_ein is False
    assert _zustand(a) is AnregungsZustand.AUS
    assert sim.anregung_phase is None
    assert not a.alarme


@pytest.mark.parametrize(("name", "wirf"), _URSACHEN, ids=[n for n, _ in _URSACHEN])
def test_majorb_schreibaufruf_scheitert_und_abschalten_scheitert_fehler_mit_alarm(
    name: str, wirf: Callable[[], BaseException]
) -> None:
    a, sim = _sim_schreibfehler(wirf, (GeneratorBleibtAn(vorgang=-1),))
    with pytest.raises(BaseException) as ei:
        a.a.starte(_auftrag())
    assert isinstance(ei.value, (AnregungsFehler, ZeitlimitFehler, KeyboardInterrupt))
    assert _zustand(a) is AnregungsZustand.FEHLER
    assert a.alarme
    assert sim.anregung_phase is not None, "Fenster bleibt offen"
    assert sim.lies_generator().signalausgabe_ein is True
    _gesperrt_neustart(a)


# --- K-M8b: Flag ``direkt``, gestoppt ohne Bestätigung, Summe am Ist-Wert --------------------


class _StopDannUnterbrechung(Simulator):
    """``stoppe_anregung`` stoppt wirklich und wird danach unterbrochen."""

    def stoppe_anregung(self) -> bool:
        super().stoppe_anregung()
        raise KeyboardInterrupt


def test_unterbrechung_in_einem_geraeteaufruf_ist_ein_fehler_auch_wenn_gestoppt() -> None:
    uhr = Testuhr()
    sim = _StopDannUnterbrechung(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    a = _mit_sim(sim, uhr)
    a.a.starte(_auftrag())
    with pytest.raises(KeyboardInterrupt):
        a.a.stoppe()
    assert sim.lies_generator().signalausgabe_ein is False  # Abschalten lief trotzdem
    assert _zustand(a) is AnregungsZustand.FEHLER, "Unterbrechung im Stop gilt als Fehler"
    assert a.alarme


class _RuecklesenMitFaktor(Simulator):
    """Meldet die Amplitude beim Lesen im Fenster um ``faktor`` verschoben (innerhalb rel_tol)."""

    faktor = 1.0

    def lies_generator(self) -> GeneratorLesung:
        ist = super().lies_generator()
        if self.anregung_phase is None or ist.amplitude_v is None:
            return ist
        return replace(ist, amplitude_v=ist.amplitude_v * self.faktor)


def test_summe_am_zurueckgelesenen_wert_obwohl_gleich_soll_innerhalb_toleranz() -> None:
    """Soll 1.0 + 1.0 = Grenze 2.0; Ist 1.0*(1+5e-10) ist gleich Soll (rel_tol 1e-9), die Summe
    liegt aber über der Grenze: Das Einschalten darf nicht folgen."""
    uhr = Testuhr()
    sim = _RuecklesenMitFaktor(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    sim.faktor = 1.0 + 5e-10
    a = _mit_sim(sim, uhr)
    with pytest.raises(AnregungsFehler, match="überschreitet"):
        a.a.starte(_auftrag(amplitude_v=1.0, offset_v=1.0))
    assert "starte_dauermessung" not in sim.aufgerufene_methoden()
    assert sim.lies_generator().signalausgabe_ein is False


def test_gestoppt_false_ohne_weiteren_fehler_ergibt_nie_ok() -> None:
    a = _Aufbau()
    a.a.starte(_auftrag())

    def stoppe_aber_unbestaetigt(lauf: object) -> tuple[bool, bool | None]:
        a.sim.stoppe_anregung()
        return True, False

    a.a._stopp_runde = stoppe_aber_unbestaetigt  # type: ignore[method-assign]
    with pytest.raises(AnregungsFehler, match="gestoppt"):
        a.a.stoppe()
    assert _zustand(a) is AnregungsZustand.FEHLER
    assert a.alarme
    assert a.sim.anregung_phase is not None, "Fenster bleibt offen"


@pytest.mark.parametrize("grenze", [10.000001, 11.0, 20.0])
def test_grenze_ueber_der_festen_obergrenze_gesperrt(grenze: float) -> None:
    """A5-3 (F6): Die feste Obergrenze 10 V gilt auch für die Probe-Anregung."""
    a = _Aufbau(grenze=grenze)
    _gesperrt(a, "obergrenze", _auftrag(amplitude_v=1.0))


def test_grenze_genau_an_der_obergrenze_erlaubt() -> None:
    a = _Aufbau(grenze=10.0)
    a.a.starte(_auftrag(amplitude_v=10.0))
    assert a.a.stoppe().ok


@pytest.mark.parametrize("grenze", [10.000001, 11.0])
def test_ablaufkonfiguration_lehnt_grenze_ueber_der_obergrenze_ab(grenze: float) -> None:
    from ldv_automation.ablauf.steuerung import AblaufKonfiguration

    with pytest.raises(ValueError, match="Obergrenze"):
        AblaufKonfiguration(generator_amplitude_max_v=grenze)
    assert AblaufKonfiguration(generator_amplitude_max_v=10.0).generator_amplitude_max_v == 10.0
