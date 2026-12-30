"""PL-090 M8 (ADR-035): Whitelist-Bedingungen des Anregungsfensters (S18-S21), default deny.

Geprüft werden die Richtlinie und der Proxy gegen das Fake-COM, nie echte Hardware.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from fake_psv_com import FakeBindung, FakeComError, FakeKnoten, FakePsv, Welt, baue_psv
from test_geraet_com_richtlinie import WURZEL, _kontext

from ldv_automation.ablauf.anregung import (
    Anregung,
    AnregungsAuftrag,
    AnregungsFehler,
    AnregungsZustand,
)
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.parameter import KATALOG as PRODUKTIV_KATALOG
from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.geraet.com.anregung_zugriff import AnregungsZugriff
from ldv_automation.geraet.com.konstanten import AcqState
from ldv_automation.geraet.com.richtlinie import (
    ANREGUNG_AUSGABE,
    ANREGUNG_SCHREIBZIELE,
    ANREGUNG_VORBEREITET,
    PRODUKTIV,
    SIGNALFORM_FLOAT_FELDER,
    erstelle_richtlinie,
    signalform_progid_problem,
)
from ldv_automation.geraet.com.whitelist import ProxyKontext, WhitelistProxy
from ldv_automation.geraet.schnittstelle import (
    AbweichungFehler,
    GeneratorSoll,
    GeraeteFehler,
    GeraeteZustand,
    GeraetNichtBereitFehler,
    VerweigertFehler,
)

GRENZE = 2.0


def _fenster(phase: str | None = ANREGUNG_VORBEREITET, **kw: Any) -> ProxyKontext:
    k = _kontext(anregung_phase=phase, amplitude_max_v=GRENZE, **kw)
    return k


def _setze(typ: str, name: str, wert: Any, kontext: ProxyKontext) -> Welt:
    welt = Welt()
    proxy = WhitelistProxy(FakeKnoten(typ, welt, {name: 0.0}), typ, PRODUKTIV, kontext)
    setattr(proxy, name, wert)
    return welt


def _verweigert(typ: str, name: str, wert: Any, kontext: ProxyKontext) -> None:
    welt = Welt()
    proxy = WhitelistProxy(FakeKnoten(typ, welt, {name: 0.0}), typ, PRODUKTIV, kontext)
    with pytest.raises(PermissionError):
        setattr(proxy, name, wert)
    assert welt.schreibende() == [], "Verweigerung darf keinen Schreibzugriff am Gerät auslösen"


GENERATOR_GUELTIG: list[tuple[str, str, Any]] = [
    ("Generator", "Active", True),
    ("Generator", "Amplitude", 1.0),
    ("Generator", "Offset", 0.5),
    ("Generator", "SteadyStateTime", 0.1),
]
GENERATOR_IDS = [f"{t}.{n}" for t, n, _ in GENERATOR_GUELTIG]


@pytest.mark.parametrize(("typ", "name", "wert"), GENERATOR_GUELTIG, ids=GENERATOR_IDS)
def test_generator_schreiben_nur_in_vorbereitet(typ: str, name: str, wert: Any) -> None:
    welt = _setze(typ, name, wert, _fenster())
    assert len(welt.schreibende()) == 1


@pytest.mark.parametrize(("typ", "name", "wert"), GENERATOR_GUELTIG, ids=GENERATOR_IDS)
@pytest.mark.parametrize("phase", [None, ANREGUNG_AUSGABE, "unbekannt"])
def test_generator_nie_im_leerlauf_oder_bei_ausgabe(
    typ: str, name: str, wert: Any, phase: str | None
) -> None:
    _verweigert(typ, name, wert, _fenster(phase))


@pytest.mark.parametrize(("typ", "name", "wert"), GENERATOR_GUELTIG, ids=GENERATOR_IDS)
def test_generator_ohne_grenze_oder_bei_eigener_messung_oder_ohne_messen(
    typ: str, name: str, wert: Any
) -> None:
    _verweigert(typ, name, wert, _kontext(anregung_phase=ANREGUNG_VORBEREITET))  # keine Grenze
    _verweigert(typ, name, wert, _fenster(eigene_messung_aktiv=True))
    _verweigert(typ, name, wert, _fenster(messen_erlaubt=False))


@pytest.mark.parametrize(
    ("name", "wert"),
    [
        ("Amplitude", 2.0000001),
        ("Amplitude", 0.0),
        ("Amplitude", -1.0),
        ("Amplitude", float("nan")),
        ("Amplitude", float("inf")),
        ("Amplitude", 1),  # int statt float
        ("Amplitude", True),
        ("Amplitude", "1.0"),
        ("Offset", 2.5),
        ("Offset", -2.5),
        ("Offset", float("nan")),
        ("Offset", None),
        ("SteadyStateTime", -0.1),
        ("SteadyStateTime", float("nan")),
        ("Active", 1),
        ("Active", "True"),
    ],
)
def test_generator_ungueltige_werte_verweigert(name: str, wert: Any) -> None:
    _verweigert("Generator", name, wert, _fenster())


def test_amplitude_genau_an_der_grenze_erlaubt() -> None:
    assert len(_setze("Generator", "Amplitude", GRENZE, _fenster()).schreibende()) == 1
    assert len(_setze("Generator", "Offset", -GRENZE, _fenster()).schreibende()) == 1


def test_signalform_objekt_nur_neu_erzeugter_proxy() -> None:
    _verweigert("Generator", "Waveform", object(), _fenster())
    _verweigert("Generator", "Waveform", None, _fenster())
    welt = Welt()
    neu = WhitelistProxy(
        FakeKnoten("NeueSignalform", welt), "NeueSignalform", PRODUKTIV, _fenster()
    )
    _setze("Generator", "Waveform", neu, _fenster())
    _verweigert("Generator", "Waveform", neu, _fenster(None))
    _verweigert("Generator", "Waveform", neu, _fenster(ANREGUNG_AUSGABE))
    fremd = WhitelistProxy(FakeKnoten("Channel", welt), "Channel", PRODUKTIV, _fenster())
    _verweigert("Generator", "Waveform", fremd, _fenster())


@pytest.mark.parametrize("name", sorted(SIGNALFORM_FLOAT_FELDER))
def test_signalformparameter_nur_im_fenster_und_gueltig(name: str) -> None:
    positiv = SIGNALFORM_FLOAT_FELDER[name]
    assert len(_setze("NeueSignalform", name, 10.0, _fenster()).schreibende()) == 1
    _verweigert("NeueSignalform", name, 10.0, _fenster(None))
    _verweigert("NeueSignalform", name, 10.0, _fenster(ANREGUNG_AUSGABE))
    _verweigert("NeueSignalform", name, 10.0, _kontext(anregung_phase=ANREGUNG_VORBEREITET))
    _verweigert("NeueSignalform", name, float("nan"), _fenster())
    _verweigert("NeueSignalform", name, -1.0, _fenster())
    if positiv:
        _verweigert("NeueSignalform", name, 0.0, _fenster())
    else:
        assert len(_setze("NeueSignalform", name, 0.0, _fenster()).schreibende()) == 1


# --- GeneratorsOn (S19) ----------------------------------------------------------------------


def test_generatorson_ein_nur_im_fenster_mit_ausgabe_bereit() -> None:
    welt = _setze("Acquisition", "GeneratorsOn", True, _fenster(ausgabe_bereit=True))
    assert len(welt.schreibende()) == 1
    _verweigert("Acquisition", "GeneratorsOn", True, _fenster())  # nicht bereit
    _verweigert("Acquisition", "GeneratorsOn", True, _fenster(None, ausgabe_bereit=True))
    # In AUSGABE (Phase wechselt vor dem Schreiben) nur mit Freigabe, sonst nie:
    assert (
        len(
            _setze(
                "Acquisition", "GeneratorsOn", True, _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=True)
            ).schreibende()
        )
        == 1
    )
    _verweigert("Acquisition", "GeneratorsOn", True, _fenster(ANREGUNG_AUSGABE))
    _verweigert("Acquisition", "GeneratorsOn", True, _fenster("unbekannt", ausgabe_bereit=True))
    _verweigert(
        "Acquisition",
        "GeneratorsOn",
        True,
        _kontext(anregung_phase=ANREGUNG_VORBEREITET, ausgabe_bereit=True),  # keine Grenze
    )
    _verweigert(
        "Acquisition",
        "GeneratorsOn",
        True,
        _fenster(ausgabe_bereit=True, eigene_messung_aktiv=True),
    )
    _verweigert(
        "Acquisition", "GeneratorsOn", True, _fenster(ausgabe_bereit=True, messen_erlaubt=False)
    )
    for ungueltig in (1, "True", None):
        _verweigert("Acquisition", "GeneratorsOn", ungueltig, _fenster(ausgabe_bereit=True))


@pytest.mark.parametrize("phase", [ANREGUNG_VORBEREITET, ANREGUNG_AUSGABE])
def test_generatorson_aus_im_fenster_erlaubt_auch_ohne_bereit(phase: str) -> None:
    welt = _setze("Acquisition", "GeneratorsOn", False, _fenster(phase))
    assert len(welt.schreibende()) == 1


def test_generatorson_aus_ohne_fenster_verweigert_fremde_ausgabe() -> None:
    _verweigert("Acquisition", "GeneratorsOn", False, _fenster(None))
    _verweigert("Acquisition", "GeneratorsOn", False, _kontext())


# --- Start (S20) -----------------------------------------------------------------------------


def _start(args: tuple[Any, ...], kontext: ProxyKontext, *, gestoppt: bool = True) -> Welt:
    welt = Welt()
    zustand = int(AcqState.STOPPED if gestoppt else AcqState.CONTINUOUS)
    knoten = FakeKnoten("Acquisition", welt, {"State": zustand}, {"Start": lambda *a: None})
    proxy = WhitelistProxy(knoten, "Acquisition", PRODUKTIV, kontext)
    assert proxy.State == zustand
    proxy.Start(*args)
    return welt


def _start_verweigert(
    args: tuple[Any, ...], kontext: ProxyKontext, *, gestoppt: bool = True
) -> None:
    welt = Welt()
    zustand = int(AcqState.STOPPED if gestoppt else AcqState.CONTINUOUS)
    knoten = FakeKnoten("Acquisition", welt, {"State": zustand}, {"Start": lambda *a: None})
    proxy = WhitelistProxy(knoten, "Acquisition", PRODUKTIV, kontext)
    _ = proxy.State
    with pytest.raises(PermissionError):
        proxy.Start(*args)
    assert "Acquisition.Start:call" not in welt.ops(), "Start darf nicht beim Gerät landen"


def test_start_nur_continuous_in_ausgabe_mit_bereit_und_gestoppt_davor() -> None:
    kontext = _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=True)
    _start((1,), kontext)
    assert kontext.eigene_messung_aktiv, "Start merkt die eigene Messung (Stop bleibt erlaubt)"


@pytest.mark.parametrize("args", [(), (0,), (2,), (1, 1), (True,), ("1",), (1.0,)])
def test_start_andere_argumente_verweigert(args: tuple[Any, ...]) -> None:
    _start_verweigert(args, _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=True))


@pytest.mark.parametrize("phase", [None, ANREGUNG_VORBEREITET])
def test_start_ausserhalb_ausgabe_verweigert(phase: str | None) -> None:
    _start_verweigert((1,), _fenster(phase, ausgabe_bereit=True))


def test_start_weitere_bedingungen() -> None:
    _start_verweigert((1,), _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=False))
    _start_verweigert((1,), _kontext(anregung_phase=ANREGUNG_AUSGABE, ausgabe_bereit=True))
    _start_verweigert((1,), _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=True, messen_erlaubt=False))
    _start_verweigert((1,), _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=True), gestoppt=False)


def test_start_ohne_state_pruefung_davor_verweigert() -> None:
    welt = Welt()
    knoten = FakeKnoten("Acquisition", welt, None, {"Start": lambda *a: None})
    proxy = WhitelistProxy(
        knoten, "Acquisition", PRODUKTIV, _fenster(ANREGUNG_AUSGABE, ausgabe_bereit=True)
    )
    with pytest.raises(PermissionError):
        proxy.Start(1)


# --- Lesen (S21) -----------------------------------------------------------------------------


def test_laser_und_punkte_lesen_ohne_fenster_aber_nur_lesend() -> None:
    welt = Welt()
    knoten = FakeKnoten(
        "Acquisition",
        welt,
        None,
        {
            "GetLaserOn": lambda i: True,
            "GetSelectedMeasPoints": lambda *a: (),
            "GetSignalAmplitudes": lambda k: (),
        },
    )
    proxy = WhitelistProxy(knoten, "Acquisition", PRODUKTIV, _kontext())
    assert proxy.GetLaserOn(1) is True
    proxy.GetSelectedMeasPoints()
    proxy.GetSelectedMeasPoints(True)
    proxy.GetSignalAmplitudes((1, 2))
    for bad in (0, 4, "1", True, 1.0):
        with pytest.raises(PermissionError):
            proxy.GetLaserOn(bad)
    with pytest.raises(PermissionError):
        proxy.GetSignalAmplitudes((0,))
    with pytest.raises(PermissionError):
        proxy.GetSelectedMeasPoints(1)
    for schreibend in ("SetLaserOn", "SetSelectedMeasPoints"):
        with pytest.raises(PermissionError):
            getattr(proxy, schreibend)(1)


# --- Strukturtests ----------------------------------------------------------------------------


def test_jedes_schreibrecht_hat_ein_leserecht() -> None:
    """Jede Schreibfreigabe verlangt die Freigabe zum Lesen desselben Mitglieds (Rücklesen)."""
    fehlen = [
        f"{typ}.{name}"
        for typ, rechte in PRODUKTIV.schreiben.items()
        for name in rechte
        if name not in PRODUKTIV.objekte.get(typ, {})
        or PRODUKTIV.objekte[typ][name].zugriff != "get"
    ]
    assert not fehlen, f"Schreibrecht ohne Leserecht: {fehlen}"


def test_anregungsschreibziele_sind_nur_die_geplanten() -> None:
    erwartet = {
        ("Generator", n) for n in ("Active", "Amplitude", "Offset", "SteadyStateTime", "Waveform")
    }
    erwartet |= {("NeueSignalform", n) for n in SIGNALFORM_FLOAT_FELDER}
    erwartet.add(("Acquisition", "GeneratorsOn"))
    assert erwartet == ANREGUNG_SCHREIBZIELE


def test_start_ohne_progid_keine_signalform_im_einstieg() -> None:
    assert not any(n.startswith("PolyWaveforms") for n in PRODUKTIV.einstieg)
    assert not any("Waveform" in n for n in PRODUKTIV.einstieg)


def test_signalform_progid_nur_mit_konfiguration_im_einstieg() -> None:
    r = erstelle_richtlinie(PRODUKTIV_KATALOG, (), ("PolyWaveforms.Sine",))
    assert "PolyWaveforms.Sine" in r.einstieg
    assert "PolyWaveforms.Sine" not in PRODUKTIV.einstieg


@pytest.mark.parametrize(
    "progid",
    [
        "Sine",
        "polywaveforms.Sine",
        "PolyWaveforms.",
        "PolyWaveforms.Si ne",
        "PolyWaveforms.S.x",
        "",
        None,
        3,
    ],
)
def test_signalform_progid_ungueltig(progid: object) -> None:
    assert signalform_progid_problem(progid) is not None


def test_signalform_progid_gueltig() -> None:
    assert signalform_progid_problem("PolyWaveforms.Sine2") is None


# --- Adapter gegen das Fake-COM (kein echtes Gerät) ---------------------------------------


def _adapter(art: ComBetriebsart = ComBetriebsart.MESSEN) -> tuple[PsvComGeraet, FakePsv, Welt]:
    welt = Welt()
    fake = baue_psv(welt)
    geraet = PsvComGeraet(
        FakeBindung(fake),
        ComKonfiguration(
            betriebsart=art,
            messdaten_wurzel=WURZEL,
            existiert=lambda p: p in welt.dateien,
        ),
    )
    geraet.verbinde()
    geraet.setze_messfreigabe(True)
    return geraet, fake, welt


def _gen_schreibzugriffe(welt: Welt) -> list[str]:
    return [
        op
        for op in welt.schreibende()
        if op.startswith(("Generator.", "Acquisition.GeneratorsOn", "Acquisition.Start"))
    ]


def test_adapter_voller_ablauf_fenster_schreiben_ausgabe_stop_aus() -> None:
    g, fake, _welt = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0, offset_v=0.25, einschwingzeit_s=0.5))
    lesung = g.lies_generator()
    assert (lesung.amplitude_v, lesung.offset_v, lesung.einschwingzeit_s) == (1.0, 0.25, 0.5)
    assert lesung.signalausgabe_ein is False
    g.schalte_signalausgabe(True)
    g.starte_dauermessung()
    assert fake.starts == [1]
    assert g.stoppe_anregung() is True
    g.schalte_signalausgabe(False)
    assert g.lies_generator().signalausgabe_ein is False
    g.schliesse_anregungsfenster()
    # danach: Generator wieder gesperrt
    with pytest.raises(VerweigertFehler):
        g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))


def test_adapter_ohne_fenster_nie_generatorzugriff_am_geraet() -> None:
    g, _, welt = _adapter()
    aufrufe: tuple[Callable[[], object], ...] = (
        lambda: g.schreibe_generator(GeneratorSoll(amplitude_v=1.0)),
        lambda: g.schalte_signalausgabe(True),
        lambda: g.schalte_signalausgabe(False),  # fremde Ausgabe wird nie angefasst
        g.starte_dauermessung,
    )
    for aufruf in aufrufe:
        with pytest.raises(VerweigertFehler):
            aufruf()
    assert _gen_schreibzugriffe(welt) == []


def test_adapter_oeffnen_ohne_grenze_oder_ohne_messen_verweigert() -> None:
    g, _, welt = _adapter()
    with pytest.raises(VerweigertFehler):
        g.oeffne_anregungsfenster(None)
    with pytest.raises(VerweigertFehler):
        g.oeffne_anregungsfenster(0.0)
    with pytest.raises(VerweigertFehler):
        g.oeffne_anregungsfenster(float("nan"))
    assert _gen_schreibzugriffe(welt) == []


def test_adapter_ueber_grenze_keine_schreibzugriffe_und_keine_freigabe() -> None:
    g, _, welt = _adapter()
    g.oeffne_anregungsfenster(1.0)
    for soll in (
        GeneratorSoll(amplitude_v=1.5),
        GeneratorSoll(amplitude_v=0.8, offset_v=0.3),
        GeneratorSoll(amplitude_v=0.0),
        GeneratorSoll(amplitude_v=float("nan")),
    ):
        with pytest.raises(VerweigertFehler):
            g.schreibe_generator(soll)
    assert _gen_schreibzugriffe(welt) == []
    with pytest.raises(VerweigertFehler):  # keine Freigabe: Einschalten verweigert
        g.schalte_signalausgabe(True)
    assert _gen_schreibzugriffe(welt) == []


def test_adapter_signalform_ohne_progid_nicht_schreibbar() -> None:
    g, _, welt = _adapter()
    g.oeffne_anregungsfenster(2.0)
    with pytest.raises(GeraeteFehler):
        g.schreibe_generator(GeneratorSoll(amplitude_v=1.0, signalform="Sinus"))
    assert not any(op.startswith("Generator.Waveform") for op in welt.schreibende())
    with pytest.raises(VerweigertFehler):  # kein Rücklesen -> keine Freigabe
        g.schalte_signalausgabe(True)


def test_adapter_start_nicht_ohne_einschalten_und_nicht_zweimal() -> None:
    g, fake, _ = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))
    with pytest.raises(VerweigertFehler):
        g.starte_dauermessung()  # Phase VORBEREITET
    assert fake.starts == []
    g.schalte_signalausgabe(True)
    g.starte_dauermessung()
    with pytest.raises(GeraeteFehler):
        g.starte_dauermessung()  # läuft schon: Zustand != gestoppt
    assert fake.starts == [1]
    g.stoppe_anregung()
    g.schalte_signalausgabe(False)
    g.schliesse_anregungsfenster()


def test_adapter_schliessen_aus_ausgabe_nur_bei_generator_aus() -> None:
    g, _, _ = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))
    g.schalte_signalausgabe(True)
    with pytest.raises(GeraeteFehler):
        g.schliesse_anregungsfenster()  # GeneratorsOn noch True: Fenster bleibt offen
    g.schalte_signalausgabe(False)  # im offenen Fenster weiter erlaubt
    g.schliesse_anregungsfenster()


def test_adapter_trennen_setzt_fenster_zurueck() -> None:
    g, _, _ = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.trenne()
    g.verbinde()
    g.setze_messfreigabe(True)
    with pytest.raises(VerweigertFehler):
        g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))


def test_adapter_ruecklesen_abweichung_gibt_keine_ausgabe_frei() -> None:
    """Gerät speichert eine andere Amplitude als geschrieben: Abweichung, keine Freigabe."""
    g, fake, welt = _adapter()
    gen = fake.props._props["GeneratorsProperties"]._methoden["Item"](1)

    def halbe_amplitude(wert: float) -> None:
        gen._props["Amplitude"] = wert / 2

    gen._setter["Amplitude"] = halbe_amplitude
    g.oeffne_anregungsfenster(2.0)
    with pytest.raises(AbweichungFehler):
        g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))
    with pytest.raises(VerweigertFehler):
        g.schalte_signalausgabe(True)
    assert "Acquisition.GeneratorsOn:set" not in welt.ops()


# --- K-M8: Summe, Freigabe zurücksetzen, Prozentgrenze ------------------------------------


def test_amplitude_plus_offset_gemeinsam_gegen_die_grenze() -> None:
    k = _fenster()
    _setze("Generator", "Amplitude", 1.5, k)
    assert k.generator_amplitude_v == 1.5
    _verweigert("Generator", "Offset", 0.6, k)  # 1.5 + 0.6 > 2.0 (einzeln beide innerhalb)
    assert len(_setze("Generator", "Offset", 0.5, k).schreibende()) == 1  # genau an der Grenze
    _verweigert("Generator", "Amplitude", 1.6, k)  # 1.6 + 0.5 > 2.0
    k2 = _fenster()
    _setze("Generator", "Offset", -0.6, k2)
    _verweigert("Generator", "Amplitude", 1.5, k2)


@pytest.mark.parametrize(
    ("typ", "name", "wert"),
    [*GENERATOR_GUELTIG, ("Generator", "Waveform", None), ("NeueSignalform", "Frequency", 10.0)],
)
def test_schreiben_im_fenster_nimmt_die_ausgabefreigabe_zurueck(
    typ: str, name: str, wert: Any
) -> None:
    k = _fenster(ausgabe_bereit=True)
    if (typ, name) == ("Generator", "Waveform"):
        wert = WhitelistProxy(FakeKnoten("NeueSignalform", Welt()), "NeueSignalform", PRODUKTIV, k)
    _setze(typ, name, wert, k)
    assert k.ausgabe_bereit is False


def test_abgelehntes_schreiben_laesst_die_freigabe_unveraendert() -> None:
    k = _fenster(ausgabe_bereit=True)
    _verweigert("Generator", "Amplitude", 9.0, k)
    assert k.ausgabe_bereit is True


@pytest.mark.parametrize("name", ["BurstStartEx", "BurstLengthEx"])
def test_burst_prozentwerte_haben_obergrenze_100(name: str) -> None:
    assert len(_setze("NeueSignalform", name, 100.0, _fenster()).schreibende()) == 1
    _verweigert("NeueSignalform", name, 100.5, _fenster())


# --- K-M8: Überlebende Mutationen ----------------------------------------------------------


def test_adapter_schliessen_aus_ausgabe_nicht_bei_laufender_messung() -> None:
    g, fake, _ = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))
    g.schalte_signalausgabe(True)
    g.schalte_signalausgabe(False)
    fake.zustand = 2  # Messung läuft
    with pytest.raises(GeraetNichtBereitFehler):
        g.schliesse_anregungsfenster()
    assert g._kontext.anregung_phase == ANREGUNG_AUSGABE
    fake.zustand = 0
    g.schliesse_anregungsfenster()
    assert g._kontext.anregung_phase is None


def test_adapter_flag_eigene_messung_bleibt_in_ausgabe_nach_stopped() -> None:
    g, fake, _ = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))
    g.schalte_signalausgabe(True)
    g.starte_dauermessung()
    assert g._kontext.eigene_messung_aktiv
    fake.zustand = 0  # Gerät meldet gestoppt (Start läuft vielleicht verzögert an)
    assert g.zustand() is GeraeteZustand.GESTOPPT
    assert g._kontext.eigene_messung_aktiv, "Flag muss in AUSGABE bleiben (spätes Start)"
    g.schalte_signalausgabe(False)
    g.schliesse_anregungsfenster()
    assert not g._kontext.eigene_messung_aktiv


def test_adapter_phase_wird_zurueckgesetzt_wenn_richtlinie_einschalten_ablehnt() -> None:
    g, _, welt = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0))
    g._kontext.eigene_messung_aktiv = True
    with pytest.raises(VerweigertFehler):
        g.schalte_signalausgabe(True)
    assert g._kontext.anregung_phase == ANREGUNG_VORBEREITET
    assert "Acquisition.GeneratorsOn:set" not in welt.ops()


def test_zugriff_oeffnen_braucht_betriebsart_messen() -> None:
    kontext = _kontext(messen_erlaubt=False)
    zugriff = AnregungsZugriff(kontext, PRODUKTIV, lambda p: None, {})
    with pytest.raises(VerweigertFehler):
        zugriff.oeffne(2.0)
    assert kontext.anregung_phase is None
    with pytest.raises(VerweigertFehler):
        AnregungsZugriff(_kontext(messen_erlaubt=True), PRODUKTIV, lambda p: None, {}).oeffne(None)


# --- K-M8b: Zurücksetzen der gemerkten Werte, Summe am Ist-Wert --------------------------------


def test_oeffne_und_zuruecksetzen_loeschen_die_gemerkten_generatorwerte() -> None:
    k = _kontext()
    z = AnregungsZugriff(k, PRODUKTIV, lambda p: None, {})
    k.generator_amplitude_v, k.generator_offset_v = 1.9, 0.1
    z.oeffne(2.0)
    assert [k.generator_amplitude_v, k.generator_offset_v] == [None, None]
    k.generator_amplitude_v, k.generator_offset_v = 1.9, 0.1
    z.setze_zurueck()
    assert [k.generator_amplitude_v, k.generator_offset_v] == [None, None]


def test_adapter_zweites_schreiben_im_selben_fenster_wird_nicht_vom_alten_paar_blockiert() -> None:
    g, _, _ = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0, offset_v=0.9))
    # altes Paar (1.0 / 0.9) darf das neue (1.9 / 0.0) nicht über die Summe ablehnen
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.9, offset_v=0.0))
    assert g.lies_generator().amplitude_v == 1.9


def test_adapter_summe_am_zurueckgelesenen_wert_ueber_der_grenze() -> None:
    """Ist 1.0*(1+5e-10) gleich Soll (rel_tol 1e-9), Summe aber über der Grenze 2.0."""
    g, fake, welt = _adapter()
    gen = fake.props._props["GeneratorsProperties"]._methoden["Item"](1)

    def zu_gross(wert: float) -> None:
        gen._props["Amplitude"] = wert * (1.0 + 5e-10)

    gen._setter["Amplitude"] = zu_gross
    g.oeffne_anregungsfenster(2.0)
    with pytest.raises(VerweigertFehler, match="Zurückgelesen"):
        g.schreibe_generator(GeneratorSoll(amplitude_v=1.0, offset_v=1.0))
    with pytest.raises(VerweigertFehler):
        g.schalte_signalausgabe(True)
    assert "Acquisition.GeneratorsOn:set" not in welt.ops()


def test_adapter_aktiv_setzt_active_und_liest_zurueck() -> None:
    """A5-3 (ADR-051): ``GeneratorSoll(aktiv=True)`` schreibt ``Generator.Active`` im Fenster."""
    g, _, welt = _adapter()
    g.oeffne_anregungsfenster(2.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=1.0, offset_v=0.0, aktiv=True))
    lesung = g.lies_generator()
    assert lesung.aktiv is True and lesung.signalausgabe_ein is False
    schreib = _gen_schreibzugriffe(welt)
    assert any(op.startswith("Generator.Active") for op in schreib)
    # Der Messweg schaltet nie selbst ein und startet nie die Dauermessung
    assert not any(
        op.startswith(("Acquisition.GeneratorsOn", "Acquisition.Start")) for op in schreib
    )


def test_adapter_aktiv_ohne_fenster_verweigert() -> None:
    g, _, welt = _adapter()
    with pytest.raises(VerweigertFehler):
        g.schreibe_generator(GeneratorSoll(amplitude_v=1.0, aktiv=True))
    assert _gen_schreibzugriffe(welt) == []


@pytest.mark.parametrize("grenze", [10.000001, 11.0, 20.0, float("inf")])
def test_adapter_grenze_ueber_der_obergrenze_verweigert(grenze: float) -> None:
    """A5-3 (F6): Die feste Obergrenze 10 V gilt auch für das Fenster der Probe-Anregung."""
    g, _, welt = _adapter()
    with pytest.raises(VerweigertFehler):
        g.oeffne_anregungsfenster(grenze)
    assert _gen_schreibzugriffe(welt) == []


def test_adapter_grenze_genau_obergrenze_ist_zulaessig() -> None:
    g, _, _ = _adapter()
    g.oeffne_anregungsfenster(10.0)
    g.schreibe_generator(GeneratorSoll(amplitude_v=10.0, offset_v=0.0))


# --- ``Start`` angenommen, aber mit Ausnahme oder spätem Anlauf (wie ``ScanEx``, M5) --------------


def _probe_mit_spaetem_start(polls: int | None, fehler: BaseException | None) -> Any:
    g, fake, welt = _adapter()
    fake.start_polls, fake.nach_start = polls, fehler
    uhr = Testuhr()
    alarme: list[str] = []
    a = Anregung(g, uhr=uhr, amplitude_max_v=2.0, sperre_gehalten=lambda: True, alarm=alarme.append)
    return a, fake, welt, uhr


@pytest.mark.parametrize("art", ["com_fehler", "strg_c"])
def test_start_wirft_und_messung_laeuft_spaeter_an_wird_gestoppt(art: str) -> None:
    fehler = FakeComError("Start kaputt") if art == "com_fehler" else KeyboardInterrupt()
    a, fake, welt, _ = _probe_mit_spaetem_start(5, fehler)
    with pytest.raises((GeraeteFehler, AnregungsFehler, KeyboardInterrupt)):
        a.starte(AnregungsAuftrag(amplitude_v=1.0, offset_v=0.0))
    assert fake.zustand == 0 and not fake.start_wartet
    assert a.zustand is AnregungsZustand.AUS  # angelaufen, gestoppt, Generator aus gelesen
    ops = welt.ops()
    nach_start = ops[ops.index("Acquisition.Start:call") :]
    assert nach_start.count("Acquisition.Stop:call") == 2
    # zuerst abschalten, dann stoppen
    assert nach_start.index("Acquisition.GeneratorsOn:set") < nach_start.index(
        "Acquisition.Stop:call"
    )


def test_start_wirft_und_bleibt_offen_alarm_dann_zweites_stoppen() -> None:
    a, _, welt, uhr = _probe_mit_spaetem_start(None, FakeComError("Start kaputt"))
    with pytest.raises(AnregungsFehler, match="ungeklärt"):
        a.starte(AnregungsAuftrag(amplitude_v=1.0, offset_v=0.0))
    assert a.zustand is AnregungsZustand.FEHLER
    beginn_s, stopps = uhr.monotonic(), welt.ops().count("Acquisition.Stop:call")
    assert a.stoppe().ok and uhr.monotonic() - beginn_s >= 5.0
    assert welt.ops().count("Acquisition.Stop:call") == stopps + 1  # Stop-Recht war noch da
