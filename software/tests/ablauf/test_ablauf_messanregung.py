"""A5-3 (ADR-051): Prüfregeln der Anregung im Messweg (rein, ohne Gerät).

Zahlen sind handrechenbar: Grenze 5 V, Amplitude plus Betrag des Offsets höchstens 5 V.
"""

from __future__ import annotations

import math
import random
from typing import Any

import pytest

from ldv_automation.ablauf.fehlerstrategie import FehlerArt
from ldv_automation.ablauf.freigabe import (
    SkriptFreigabe,
    anregung_grenze_v,
    pruefe_anregung_reihe,
    pruefe_messanregung,
)
from ldv_automation.domaene.eintraege import Messung
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    ANREGUNGSKATALOG,
    KATALOG,
    trenne_anregung,
)

FREI5 = SkriptFreigabe(aufbau_geprueft=True, anregung_erlaubt=True, anregung_amplitude_max_v=5.0)
OHNE = SkriptFreigabe(aufbau_geprueft=True)


def _p(a: Any = 2.0, o: Any = 0.0, **extra: Any) -> dict[str, Any]:
    return {"generator.amplitude_v": a, "generator.offset_v": o, **extra}


def test_obergrenze_ist_10_v_und_katalog_unveraendert() -> None:
    assert AMPLITUDE_OBERGRENZE_V == 10.0
    assert "generator.amplitude_v" not in KATALOG
    assert "generator.amplitude_v" in ANREGUNGSKATALOG and "generator.offset_v" in ANREGUNGSKATALOG


# --- Messung.parameter ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "parameter",
    [
        _p(10.0, 0.0),
        _p(0.001, -10.0),
        _p(1.0, 1.0, **{"generator.signalform": "Sine"}),
        _p(1.0, 0.0, **{"generator.einschwingzeit_s": 0.0}),
    ],
)
def test_messung_nimmt_gueltige_anregung_an(parameter: dict[str, Any]) -> None:
    Messung(name="M", einstellungsdatei=None, parameter=parameter)


@pytest.mark.parametrize(
    "parameter",
    [
        _p(10.000001),
        _p(11.0),
        _p(0.0),
        _p(-1.0),
        _p(math.nan),
        _p(math.inf),
        _p(True),
        _p(1.0, 10.000001),
        _p(1.0, math.nan),
        _p(1.0, "0"),
        _p(1.0, 0.0, **{"generator.einschwingzeit_s": -0.1}),
        _p(1.0, 0.0, **{"generator.aktiv": True}),
        _p(1.0, 0.0, **{"generator.signalausgabe_ein": True}),
        {"generator.amplitude_v": 1.0, "fft.start_frequenz_hz": 0.0},
    ],
)
def test_messung_verwirft_ungueltige_anregung(parameter: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        Messung(name="M", einstellungsdatei=None, parameter=parameter)


def test_trenne_anregung_trennt_die_praefixe() -> None:
    rest, anregung = trenne_anregung({"fft.linien": 800, **_p(1.0, 0.5)})
    assert rest == {"fft.linien": 800}
    assert anregung == _p(1.0, 0.5)


# --- SkriptFreigabe ------------------------------------------------------------------------


def test_freigabe_ohne_anregung_ist_standard() -> None:
    assert OHNE.anregung_erlaubt is False and OHNE.anregung_amplitude_max_v is None


@pytest.mark.parametrize("wert", [10.0, 0.1, 5, 1e-9])
def test_freigabe_gueltige_grenze(wert: float) -> None:
    f = SkriptFreigabe(aufbau_geprueft=True, anregung_erlaubt=True, anregung_amplitude_max_v=wert)
    assert f.anregung_amplitude_max_v == wert


@pytest.mark.parametrize(
    "wert", [11.0, 10.000001, 0.0, -1.0, math.nan, math.inf, -math.inf, True, None, "5"]
)
def test_freigabe_ungueltige_grenze_mit_erklaerung(wert: Any) -> None:
    with pytest.raises(ValueError, match="anregung"):
        SkriptFreigabe(aufbau_geprueft=True, anregung_erlaubt=True, anregung_amplitude_max_v=wert)


def test_freigabe_grenze_ohne_erklaerung_ist_widerspruch() -> None:
    with pytest.raises(ValueError):
        SkriptFreigabe(aufbau_geprueft=True, anregung_amplitude_max_v=2.0)
    with pytest.raises(ValueError):
        SkriptFreigabe(aufbau_geprueft=True, anregung_erlaubt=1)  # type: ignore[arg-type]


def test_protokollfeld_der_freigabe_nennt_die_erklaerung() -> None:
    from ldv_automation.ablauf.freigabe import FreigabeNachweis

    nachweis = FreigabeNachweis(
        freigabe=FREI5,
        erste_messung=(),
        erste_messung_id="x",
        messreihe_sha256="0" * 64,
        erteilt="2026-12-21T10:00:00+01:00",
    )
    feld = nachweis.protokoll()
    assert feld["anregung_erlaubt"] is True and feld["anregung_amplitude_max_v"] == 5.0


# --- Grenze und Messregel --------------------------------------------------------------------


def test_grenze_ist_das_minimum_und_nie_ueber_der_obergrenze() -> None:
    assert anregung_grenze_v(FREI5, None) == 5.0
    assert anregung_grenze_v(FREI5, 3.0) == 3.0
    assert anregung_grenze_v(FREI5, 8.0) == 5.0
    assert anregung_grenze_v(OHNE, 3.0) is None  # ohne Erklärung keine Grenze: gesperrt
    assert anregung_grenze_v(None, 3.0) is None


def test_ohne_anregung_ist_alles_gedeckt() -> None:
    assert pruefe_messanregung({"fft.linien": 800}, freigabe=OHNE, konfig_max_v=None) is None
    ok, text = pruefe_anregung_reihe(
        (Messung(name="M", einstellungsdatei=None),), freigabe=None, konfig_max_v=None
    )
    assert ok and "Keine Anregung" in text


@pytest.mark.parametrize(
    ("a", "o", "erlaubt"),
    [
        (5.0, 0.0, True),  # genau an der Grenze
        (4.0, 1.0, True),
        (4.0, -1.0, True),
        (4.0, 1.000001, False),
        (4.0, -1.000001, False),
        (5.000001, 0.0, False),
        (2.0, 3.0, True),
        (2.0, 3.5, False),
    ],
)
def test_summe_aus_amplitude_und_betrag_offset_gegen_die_grenze(
    a: float, o: float, erlaubt: bool
) -> None:
    problem = pruefe_messanregung(_p(a, o), freigabe=FREI5, konfig_max_v=None)
    assert (problem is None) is erlaubt
    if problem is not None:
        assert problem[0] is FehlerArt.VERWEIGERT


def test_konfigurationsgrenze_wirkt_als_minimum() -> None:
    assert pruefe_messanregung(_p(2.9), freigabe=FREI5, konfig_max_v=3.0) is None
    problem = pruefe_messanregung(_p(3.1), freigabe=FREI5, konfig_max_v=3.0)
    assert problem is not None and problem[0] is FehlerArt.VERWEIGERT


def test_nicht_erklaert_ist_verweigert() -> None:
    problem = pruefe_messanregung(_p(), freigabe=OHNE, konfig_max_v=None)
    assert problem is not None and problem[0] is FehlerArt.VERWEIGERT
    assert "anregung_erlaubt" in problem[1]
    assert pruefe_messanregung(_p(), freigabe=None, konfig_max_v=None) is not None


def test_pflichtwerte_fehlen_ist_vorpruefung() -> None:
    for parameter in ({"generator.amplitude_v": 1.0}, {"generator.offset_v": 0.0}):
        problem = pruefe_messanregung(parameter, freigabe=FREI5, konfig_max_v=None)
        assert problem is not None and problem[0] is FehlerArt.VORPRUEFUNG


def test_fremder_schluessel_ist_vorpruefung_auch_an_der_konstruktion_vorbei() -> None:
    m = Messung(name="M", einstellungsdatei=None, parameter=_p())
    for schluessel in ("generator.aktiv", "generator.signalausgabe_ein", "generator.x"):
        object.__setattr__(m, "parameter", {**_p(), schluessel: True})
        problem = pruefe_messanregung(m.parameter, freigabe=FREI5, konfig_max_v=None)
        assert problem is not None and problem[0] is FehlerArt.VORPRUEFUNG


def test_trockenlauf_prueft_nur_die_form() -> None:
    # ohne Freigabe, aber formal gültig: ok; formal ungültig: Vorprüfung
    assert (
        pruefe_messanregung(_p(9.0), freigabe=None, konfig_max_v=None, freigabe_pruefen=False)
        is None
    )
    problem = pruefe_messanregung(
        {"generator.amplitude_v": 1.0}, freigabe=None, konfig_max_v=None, freigabe_pruefen=False
    )
    assert problem is not None and problem[0] is FehlerArt.VORPRUEFUNG


def test_reihe_nennt_die_erste_nicht_gedeckte_messung() -> None:
    gut = Messung(name="gut", einstellungsdatei=None, parameter=_p(2.0, 0.0))
    schlecht = Messung(name="schlecht", einstellungsdatei=None, parameter=_p(5.0, 1.0))
    ok, text = pruefe_anregung_reihe((gut, schlecht), freigabe=FREI5, konfig_max_v=None)
    assert not ok and "schlecht" in text
    ok, text = pruefe_anregung_reihe((gut,), freigabe=FREI5, konfig_max_v=None)
    assert ok and "gedeckt" in text
    ok, _ = pruefe_anregung_reihe((gut,), freigabe=OHNE, konfig_max_v=None)
    assert not ok


def test_eigenschaft_nie_ueber_dem_minimum_aus_freigabe_konfiguration_und_obergrenze() -> None:
    """Zufallsprüfung mit festem Seed (hypothesis ist keine Projektabhängigkeit)."""
    zufall = random.Random(20261221)
    for _ in range(2000):
        amplitude = zufall.uniform(1e-6, 10.0)
        offset = zufall.uniform(-10.0, 10.0)
        freigabe_v = zufall.uniform(1e-3, 10.0)
        konfig_v = zufall.choice([None, zufall.uniform(1e-3, 10.0)])
        f = SkriptFreigabe(
            aufbau_geprueft=True, anregung_erlaubt=True, anregung_amplitude_max_v=freigabe_v
        )
        grenze = min(
            freigabe_v, konfig_v if konfig_v is not None else math.inf, AMPLITUDE_OBERGRENZE_V
        )
        problem = pruefe_messanregung(_p(amplitude, offset), freigabe=f, konfig_max_v=konfig_v)
        if amplitude + abs(offset) > grenze:
            assert problem is not None
        if problem is None:
            assert amplitude + abs(offset) <= grenze


# --- Steuerung ohne Skript-Freigabe und Trockenlauf (ohne Gerät) ---------------------------------


def _durchgang(tmp_path: Any, parameter: dict[str, Any], *, trockenlauf: bool) -> Any:
    from ablauf_hilfen import aufbau, ist_zustand, messung

    from ldv_automation.ablauf.steuerung import DurchgangZustand

    a = aufbau(tmp_path, [messung(tmp_path, "M1", parameter=parameter, zeitlimit_s=60.0)])
    a.starte(trockenlauf=trockenlauf)
    a.laufe_bis(
        lambda: (
            a.steuerung.zustand
            in (
                DurchgangZustand.BEENDET,
                DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG,
                DurchgangZustand.GERAET_UNKLAR,
            )
        )
    )
    del ist_zustand
    return a


def test_anregung_ohne_skript_freigabe_ist_vorpruefung_ohne_geraetezugriff(tmp_path: Any) -> None:
    a = _durchgang(tmp_path, _p(), trockenlauf=False)
    eintrag = a.ws.eintraege()[0]
    assert eintrag.zustand.value == "fehler"
    fehler = a.protokoll("2026-11-02_Messergebnis")["fehler"]
    assert isinstance(fehler, dict) and fehler["art"] == "vorpruefung"
    assert "Skript" in str(fehler["text"])
    aufrufe = a.sim.aufgerufene_methoden()
    assert "starte_scan" not in aufrufe and "schreibe_generator" not in aufrufe
    assert "oeffne_anregungsfenster" not in aufrufe


def test_trockenlauf_mit_anregung_prueft_nur_die_form_und_schreibt_nie_den_generator(
    tmp_path: Any,
) -> None:
    a = _durchgang(tmp_path, _p(9.0, 0.5), trockenlauf=True)
    assert a.ws.eintraege()[0].zustand.value == "fertig"
    aufrufe = a.sim.aufgerufene_methoden()
    assert "schreibe_generator" not in aufrufe and "oeffne_anregungsfenster" not in aufrufe
    assert "starte_scan" not in aufrufe
    # der Generator-Schlüssel geht nie durch setze_parameter
    assert all(
        "generator" not in str(argumente)
        for name, argumente in a.sim._aufrufe
        if name in ("setze_parameter", "lies_parameter")
    )


def test_trockenlauf_mit_formal_ungueltiger_anregung_ist_vorpruefung(tmp_path: Any) -> None:
    a = _durchgang(tmp_path, {"generator.amplitude_v": 1.0}, trockenlauf=True)
    eintrag = a.ws.eintraege()[0]
    assert eintrag.zustand.value == "fehler"
    assert "schreibe_generator" not in a.sim.aufgerufene_methoden()
