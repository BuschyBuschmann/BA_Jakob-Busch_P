"""PL-090 M9 (R-092, ADR-035): Probe-Anregung in der Steuerung, gegen den Simulator.

Sicherheitsvorbedingungen werden einzeln und als Wahrheitstabelle geprüft; jede Ablehnung geschieht
ohne Anregungsaufruf am Gerät, jeder Pfad endet mit ``GeneratorsOn = False`` (Rücklesen).
"""

from __future__ import annotations

import itertools
import json
import math
import threading
import time
from pathlib import Path

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung

import ldv_automation.ablauf.steuerung as steuerung_modul
from ldv_automation.ablauf.anregung import (
    CODE_AMPLITUDE_MAX,
    CODE_OBERGRENZE,
    AnregungsAuftrag,
    AnregungsZustand,
)
from ldv_automation.ablauf.probe import (
    CODE_NICHT_MOEGLICH,
    PHASE_AUSGABE,
    PHASE_BEENDET,
    PHASE_FEHLER,
    PHASE_GESPERRT,
    PHASE_UNKLAR,
    ProbeHaken,
    ProbeLauf,
    ProbeMoeglich,
    ProbeVoraussetzungen,
    probe_grenze,
    probe_moeglich,
)
from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import GeraeteFehler
from ldv_automation.geraet.simulator import (
    GeneratorBleibtAn,
    GeneratorFehler,
    HaengenderAufruf,
    LangsamerAufruf,
    SimulatorKonfiguration,
)
from ldv_automation.protokoll.version import BuildInfo

GRENZE_V = 2.0
ANREGUNGSAUFRUFE = frozenset(
    {
        "oeffne_anregungsfenster",
        "schreibe_generator",
        "schalte_signalausgabe",
        "starte_dauermessung",
        "stoppe_anregung",
        "schliesse_anregungsfenster",
    }
)
SAUBER = BuildInfo(paket_version="0.1.0", git_hash="a" * 40, git_dirty=False, quelle="test")
DIRTY = BuildInfo(paket_version="0.1.0", git_hash="a" * 40, git_dirty=True, quelle="test")
UNBEKANNT = BuildInfo(paket_version="0.1.0", git_hash=None, git_dirty=None, quelle="test")


def _haken(*, sperre: bool | None = True) -> ProbeHaken:
    return ProbeHaken(sperre_gehalten=(lambda: sperre) if sperre is not None else None)


def _bereit(
    tmp_path: Path,
    *,
    grenze: float | None = GRENZE_V,
    haken: ProbeHaken | None = None,
    build: BuildInfo = SAUBER,
    einstellungen: bool = True,
    messpunkt: int | None = 1,
    **kw: object,
) -> Aufbau:
    kw.setdefault("sim_konfiguration", SimulatorKonfiguration(generatoren_an=False))
    a = aufbau(
        tmp_path,
        [],
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=grenze),
        probe_haken=haken if haken is not None else _haken(),
        build=build,
        **kw,  # type: ignore[arg-type]
    )
    if einstellungen:
        a.steuerung.setze_einstellungen({"fft.linien": 800})
        a.steuerung.schritt()
        assert a.steuerung.momentaufnahme().einstellungen_ergebnis.status == "gesetzt"  # type: ignore[union-attr]
    if messpunkt is not None:
        a.steuerung.setze_probe_messpunkt(messpunkt)
    return a


def _auftrag(**kw: float) -> AnregungsAuftrag:
    return AnregungsAuftrag(
        amplitude_v=kw.get("amplitude_v", 1.0), offset_v=kw.get("offset_v", 0.0)
    )


def _start(
    a: Aufbau, auftrag: AnregungsAuftrag | None = None, *, eingabe: float | None = GRENZE_V
) -> int:
    nummer = a.steuerung.probe_start(auftrag or _auftrag(), amplitude_max_v=eingabe)
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().probe_befehle_fertig >= nummer
    return nummer


def _stopp(a: Aufbau) -> int:
    nummer = a.steuerung.probe_stopp()
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().probe_befehle_fertig >= nummer
    return nummer


def _anregungsaufrufe(a: Aufbau) -> list[str]:
    return [n for n, _ in a.sim.aufrufe if n in ANREGUNGSAUFRUFE]


def _generator_aus(a: Aufbau) -> bool:
    """Rücklesen am Simulator; nach dem Trennen aus dem internen Modell (Verbindung ist zu)."""
    try:
        return a.sim.lies_generator().signalausgabe_ein is False
    except GeraeteFehler:
        return a.sim._modell.werte.get("generator.signalausgabe_ein") is False


def _probe(a: Aufbau):  # type: ignore[no-untyped-def]
    return a.steuerung.momentaufnahme().probe


# --- probe_moeglich: Wahrheitstabelle der Ausgrau-Bedingungen --------------------------------


def _voraussetzungen(**kw: object) -> ProbeVoraussetzungen:
    basis: dict[str, object] = {
        "einstellungen_gesetzt": True,
        "messpunkt_gesetzt": True,
        "verbunden": True,
        "ruhe": True,
        "betriebssperre_gehalten": True,
    }
    basis.update(kw)
    return ProbeVoraussetzungen(**basis)  # type: ignore[arg-type]


def test_probe_moeglich_alle_erfuellt() -> None:
    ergebnis = probe_moeglich(_voraussetzungen())
    assert ergebnis.moeglich and ergebnis.gruende == () and ergebnis.text == ""


@pytest.mark.parametrize(
    "feld",
    [
        "einstellungen_gesetzt",
        "messpunkt_gesetzt",
        "verbunden",
        "ruhe",
        "betriebssperre_gehalten",
    ],
)
def test_probe_moeglich_jede_bedingung_einzeln_sperrt(feld: str) -> None:
    ergebnis = probe_moeglich(_voraussetzungen(**{feld: False}))
    assert not ergebnis.moeglich and len(ergebnis.gruende) == 1


def test_probe_moeglich_kennt_keinen_git_stand() -> None:
    """SPERR-UMB-1 (S-04): Der Git-Stand ist keine Ausgrau-Bedingung mehr."""
    with pytest.raises(TypeError):
        _voraussetzungen(git_dirty=True)


def test_probe_moeglich_wahrheitstabelle_gegen_unabhaengiges_orakel() -> None:
    bools = ("einstellungen_gesetzt", "messpunkt_gesetzt", "verbunden", "ruhe",
             "betriebssperre_gehalten")  # fmt: skip
    for werte in itertools.product((False, True), repeat=len(bools)):
        kw = dict(zip(bools, werte, strict=True))
        ergebnis = probe_moeglich(_voraussetzungen(**kw))
        assert ergebnis.moeglich is all(werte), kw
        # jede verletzte Bedingung steht als eigener Grund da
        assert len(ergebnis.gruende) == sum(1 for w in werte if not w)


# --- Amplitudengrenze: Pflichteingabe (S-40) ---------------------------------------------------

UNGUELTIG = [None, 0.0, -1.0, float("nan"), float("inf"), True, "2", 10**400, 10**5000]
IDS = [str(k) for k in range(len(UNGUELTIG))]  # 10**5000 hat keine Textdarstellung


@pytest.mark.parametrize("eingabe", UNGUELTIG, ids=IDS)
@pytest.mark.parametrize("konfig", [None, 1.0])
def test_probe_grenze_ohne_gueltige_eingabe_gibt_es_keine(
    eingabe: object, konfig: float | None
) -> None:
    """Die Konfiguration ersetzt die Eingabe nie; es wird kein Wert ergänzt."""
    g = probe_grenze(eingabe, konfig)
    assert g.wert_v is None and g.code == CODE_AMPLITUDE_MAX and "Amplitudengrenze" in g.grund


@pytest.mark.parametrize(
    ("eingabe", "konfig", "erwartet"),
    [(2.0, None, 2.0), (2.0, 1.0, 1.0), (1.0, 2.0, 1.0), (10.0, None, 10.0), (3, None, 3.0)],
)
def test_probe_grenze_minimum_aus_eingabe_und_konfiguration(
    eingabe: float, konfig: float | None, erwartet: float
) -> None:
    g = probe_grenze(eingabe, konfig)
    assert g.wert_v == erwartet and g.grund == "" and g.code is None


def test_probe_grenze_ueber_der_obergrenze_wird_abgelehnt_nicht_gekuerzt() -> None:
    g = probe_grenze(math.nextafter(10.0, 11.0), 1.0)
    assert g.wert_v is None and g.code == CODE_OBERGRENZE


@pytest.mark.parametrize("eingabe", [None, 0.0, -1.0, float("nan"), float("inf"), 10.5, 10**400])
def test_start_ohne_gueltige_eingabe_gesperrt_ohne_geraeteaufruf(
    tmp_path: Path, eingabe: float | None
) -> None:
    a = _bereit(tmp_path)  # Konfiguration nennt eine gültige Grenze: genügt nicht
    assert a.steuerung.probe_moeglich().moeglich
    _start(a, eingabe=eingabe)
    status = _probe(a)
    assert status.phase == PHASE_GESPERRT and "Amplitudengrenze" in (status.meldung or "")
    assert _anregungsaufrufe(a) == [] and a.sim.anregung_phase is None and _generator_aus(a)
    json.dumps(status.als_dict(), allow_nan=False)  # NaN/inf stehen nie im Protokoll


@pytest.mark.parametrize(
    ("eingabe", "konfig", "amplitude", "laeuft"),
    [
        (1.5, None, 1.5, True),
        (1.5, None, 1.6, False),
        (3.0, 1.5, 1.6, False),
        (3.0, 1.5, 1.5, True),
        (1.5, 3.0, 1.6, False),
    ],
)
def test_wirksame_grenze_beim_start(
    tmp_path: Path, eingabe: float, konfig: float | None, amplitude: float, laeuft: bool
) -> None:
    a = _bereit(tmp_path, grenze=konfig)
    _start(a, _auftrag(amplitude_v=amplitude), eingabe=eingabe)
    status = _probe(a)
    assert status.phase == (PHASE_AUSGABE if laeuft else PHASE_GESPERRT)
    assert status.amplitude_max_v == min(eingabe, konfig if konfig is not None else eingabe)
    assert status.amplitude_max_eingabe_v == eingabe
    if laeuft:
        _stopp(a)
    assert _generator_aus(a)


@pytest.mark.parametrize("build", [DIRTY, UNBEKANNT], ids=["lokal_geaendert", "unbekannt"])
def test_probe_laeuft_trotz_unbekanntem_oder_geaendertem_git_stand(
    tmp_path: Path, build: BuildInfo
) -> None:
    """SPERR-UMB-1 (S-04): ``git_dirty`` True oder None sperrt die Probe nicht mehr."""
    a = _bereit(tmp_path, build=build)
    assert a.steuerung.probe_moeglich().moeglich
    _start(a)
    status = _probe(a)
    assert status.phase != PHASE_GESPERRT, status


# --- Normalpfad -----------------------------------------------------------------------------


def test_normalpfad_start_takt_stopp_und_protokoll(tmp_path: Path) -> None:
    a = _bereit(tmp_path, messpunkt=3)
    assert a.steuerung.probe_moeglich().moeglich
    _start(a)
    stand = a.steuerung.momentaufnahme()
    assert stand.probe.phase == PHASE_AUSGABE and stand.probe.ok and stand.probe_aktiv
    assert stand.probe.ergebnis is not None and stand.probe.ergebnis.signalausgabe_ein is True
    assert stand.probe.messpunkt == 3
    assert not stand.probe_moeglich.moeglich  # keine Ruhe: Start ist ausgegraut
    # Takt: Aussteuerung und Generator werden live gelesen
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    live = _probe(a)
    assert live.aussteuerung is not None
    assert live.aussteuerung.pegel_prozent == (35.0, 20.0, 20.0)
    assert live.aussteuerung_max_prozent == 35.0 and live.aussteuerung_fehler is None
    assert live.generator is not None and live.generator.signalausgabe_ein is True
    _stopp(a)
    ende = _probe(a)
    assert ende.phase == PHASE_BEENDET and ende.ok and not a.steuerung.momentaufnahme().probe_aktiv
    assert ende.stopp is not None and ende.stopp.ok and ende.stopp.generator_aus_gelesen is True
    assert _generator_aus(a) and a.sim.anregung_phase is None
    # Zweites Stoppen ist ohne Wirkung am Gerät
    vorher = len(_anregungsaufrufe(a))
    _stopp(a)
    assert len(_anregungsaufrufe(a)) == vorher
    arten = [e.art for e in a.ereignisse]
    assert "probe" in arten and "probe_alarm" not in arten


def test_probe_steht_im_naechsten_messprotokoll_schema_4(tmp_path: Path) -> None:
    ordner = tmp_path / "ablauf"
    ordner.mkdir()
    a = aufbau(
        tmp_path,
        [messung(ordner, "M1")],
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=GRENZE_V),
        probe_haken=_haken(),
        build=SAUBER,
        sim_konfiguration=SimulatorKonfiguration(generatoren_an=False),
    )
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    a.steuerung.setze_probe_messpunkt(2)
    _start(a, _auftrag(amplitude_v=0.5, offset_v=0.25), eingabe=3.0)
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    _stopp(a)
    a.starte(trockenlauf=False)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.BEENDET
    protokoll = a.protokoll("2026-11-02_Messergebnis")
    assert protokoll["schema_version"] == 4
    anregung = protokoll["anregung"]
    assert isinstance(anregung, dict) and len(anregung["proben"]) == 1
    probe = anregung["proben"][0]
    assert probe["phase"] == PHASE_BEENDET and probe["ok"] is True and probe["messpunkt"] == 2
    assert probe["auftrag"]["amplitude_v"] == 0.5 and probe["auftrag"]["offset_v"] == 0.25
    assert probe["amplitude_max_v"] == GRENZE_V  # Konfiguration ist kleiner als die Eingabe
    assert probe["amplitude_max_eingabe_v"] == 3.0
    assert probe["start_ergebnis"]["signalausgabe_ein"] is True
    assert probe["stopp"]["generator_aus_gelesen"] is True and probe["stopp"]["ok"] is True
    assert probe["aussteuerung_max_prozent"] == 35.0
    assert anregung["hinweise"]


def test_messprotokoll_ohne_probe_hat_anregung_null(tmp_path: Path) -> None:
    ordner = tmp_path / "ablauf"
    ordner.mkdir()
    a = aufbau(tmp_path, [messung(ordner, "M1")])
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.protokoll("2026-11-02_Messergebnis")["anregung"] is None


# --- Sicherheit: fail-closed ohne Amplitudengrenze (O16 offen) -------------------------------


def test_zustandsmaschine_sperrt_auch_wenn_probe_moeglich_umgangen_wird(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mutationsprobe: ``probe_moeglich`` immer ``True`` -> die Zustandsmaschine sperrt trotzdem."""
    monkeypatch.setattr(
        steuerung_modul,
        "_probe_moeglich",
        lambda v: ProbeMoeglich(True),
    )
    a = _bereit(tmp_path, grenze=None)
    _start(a, eingabe=None)
    status = _probe(a)
    assert status.phase == PHASE_GESPERRT and status.code == CODE_AMPLITUDE_MAX
    assert _anregungsaufrufe(a) == [] and _generator_aus(a)


@pytest.mark.parametrize(
    ("name", "bauen"),
    [
        ("einstellungen", {"einstellungen": False}),
        ("messpunkt", {"messpunkt": None}),
        ("betriebssperre", {"haken": _haken(sperre=False)}),
        ("betriebssperre_ohne_haken", {"haken": _haken(sperre=None)}),
    ],
)
def test_jede_fehlende_bedingung_sperrt_ohne_geraeteaufruf(
    tmp_path: Path, name: str, bauen: dict[str, object]
) -> None:
    a = _bereit(tmp_path, **bauen)  # type: ignore[arg-type]
    assert not a.steuerung.probe_moeglich().moeglich, name
    _start(a)
    status = _probe(a)
    assert status.phase == PHASE_GESPERRT and status.code == CODE_NICHT_MOEGLICH, name
    assert _anregungsaufrufe(a) == [], name
    assert a.sim.anregung_phase is None and _generator_aus(a), name


def test_einstellungen_die_nur_teilweise_gesetzt_sind_gelten_nicht(tmp_path: Path) -> None:
    a = _bereit(tmp_path, einstellungen=False)
    a.steuerung.setze_einstellungen({"kanal.1.eingangsbereich_v": 10.0, "kanal.2.aktiv": False})
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().einstellungen_ergebnis.status == "teilweise"  # type: ignore[union-attr]
    assert not a.steuerung.probe_moeglich().moeglich
    # ein abgelehnter Versuch ändert daran nichts, ein vollständiges Setzen schon
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.probe_moeglich().moeglich
    a.steuerung.setze_einstellungen({"fft.aufloesung_hz": 1.0})  # Anzeigefeld: abgelehnt
    a.steuerung.schritt()
    assert a.steuerung.probe_moeglich().moeglich


def test_nach_dem_trennen_und_neuverbinden_sind_einstellungen_und_punkt_vergessen(
    tmp_path: Path,
) -> None:
    a = _bereit(tmp_path)
    assert a.steuerung.probe_moeglich().moeglich
    a.steuerung.trenne()
    a.steuerung.schritt()
    a.steuerung.verbinde()
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().probe_messpunkt is None
    ergebnis = a.steuerung.probe_moeglich()
    assert not ergebnis.moeglich and "kein Messpunkt" in ergebnis.text
    assert "Einstellungen" in ergebnis.text


def test_nicht_verbunden_ist_gesperrt(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [],
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=GRENZE_V),
        probe_haken=_haken(),
        build=SAUBER,
        verbinden=False,
        sim_konfiguration=SimulatorKonfiguration(generatoren_an=False),
    )
    assert not a.steuerung.probe_moeglich().moeglich
    _start(a)
    assert _probe(a).phase == PHASE_GESPERRT and _anregungsaufrufe(a) == []


# --- Messpunktwahl ---------------------------------------------------------------------------


def test_messpunkt_wird_gegen_die_geraetezahl_geprueft(tmp_path: Path) -> None:
    a = _bereit(tmp_path, messpunkt=None)
    anzahl = SimulatorKonfiguration().punkte_anzahl
    for schlecht in (0, -1, anzahl + 1, True, 1.5, "1"):
        with pytest.raises(ValueError, match="Messpunkt"):
            a.steuerung.setze_probe_messpunkt(schlecht)  # type: ignore[arg-type]
    assert a.steuerung.momentaufnahme().probe_messpunkt is None
    a.steuerung.setze_probe_messpunkt(anzahl)
    assert a.steuerung.momentaufnahme().probe_messpunkt == anzahl
    a.steuerung.setze_probe_messpunkt(None)
    assert a.steuerung.momentaufnahme().probe_messpunkt is None


def test_messpunkt_waehrend_der_probe_nicht_aenderbar(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    _start(a)
    with pytest.raises(ValueError, match="nicht änderbar"):
        a.steuerung.setze_probe_messpunkt(2)
    _stopp(a)
    a.steuerung.setze_probe_messpunkt(2)


def test_fehlerhafte_sperrpruefung_sperrt(tmp_path: Path) -> None:
    def kaputt() -> bool:
        raise RuntimeError("Sperre defekt")

    haken = ProbeHaken(sperre_gehalten=kaputt)
    a = _bereit(tmp_path, haken=haken)
    assert not a.steuerung.probe_moeglich().moeglich
    _start(a)
    assert _probe(a).phase == PHASE_GESPERRT and _anregungsaufrufe(a) == []


# --- Aussteuerung ----------------------------------------------------------------------------


def test_aussteuerung_nicht_lesbar_beendet_die_probe_nicht(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        drehbuch=(
            GeneratorFehler(vorgang=-1, methode="lies_aussteuerung", text="GetSignal kaputt"),
        ),
    )
    _start(a)
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    status = _probe(a)
    assert status.phase == PHASE_AUSGABE and status.ok
    assert status.aussteuerung_fehler == "GetSignal kaputt" and status.aussteuerung is None
    _stopp(a)
    assert _probe(a).phase == PHASE_BEENDET and _generator_aus(a)


def test_aussteuerung_ueber_maximalpegel_wird_markiert(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        sim_konfiguration=SimulatorKonfiguration(
            generatoren_an=False, aussteuerung_prozent=(120.0, 5.0)
        ),
    )
    _start(a)
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    status = _probe(a)
    assert status.aussteuerung is not None and status.aussteuerung.ueber_maximalpegel
    assert status.aussteuerung_max_prozent == 120.0
    _stopp(a)
    assert _probe(a).protokollsatz()["aussteuerung_ueber_maximalpegel"] is True


def test_takt_ist_nicht_haeufiger_als_poll_s(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    _start(a)
    vorher = [n for n, _ in a.sim.aufrufe].count("lies_aussteuerung")
    for _ in range(5):
        a.steuerung.schritt()  # Testuhr steht still: nichts fällig
    assert [n for n, _ in a.sim.aufrufe].count("lies_aussteuerung") == vorher
    a.uhr.vorstellen(0.6)
    a.steuerung.schritt()
    assert [n for n, _ in a.sim.aufrufe].count("lies_aussteuerung") == vorher + 1
    _stopp(a)


def test_dauermessung_endet_von_selbst_stoppweg_laeuft(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    _start(a)
    a.sim._dauer = False  # PSV-Anwender stoppt in PSV
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    status = _probe(a)
    assert status.phase == PHASE_BEENDET and "von selbst" in (status.meldung or "")
    assert _generator_aus(a) and a.sim.anregung_phase is None
    assert not a.steuerung.momentaufnahme().probe_aktiv


# --- Fehlerpfade ----------------------------------------------------------------------------


def test_stoppweg_unvollstaendig_ist_fehler_mit_alarm_und_sperrt_trennen(tmp_path: Path) -> None:
    a = _bereit(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    _start(a)
    _stopp(a)
    status = _probe(a)
    assert status.phase == PHASE_FEHLER and not status.ok
    assert a.steuerung.momentaufnahme().probe_aktiv  # Fenster offen, Generator evtl. an
    assert any(e.art == "probe_alarm" for e in a.ereignisse)
    # nie still: ein neuer Start ist gesperrt, bis der Stopp gelingt
    _start(a)
    assert _probe(a).phase == PHASE_FEHLER  # Fehlerstatus bleibt sichtbar
    assert any(
        e.art == "befehl_verworfen" and e.daten["befehl"] == "probe_start" for e in a.ereignisse
    )
    assert a.steuerung.momentaufnahme().probe_aktiv
    # Trennen wird verworfen: der Generator ist nicht als aus bestätigt
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().verbindung is not None
    assert any(e.art == "befehl_verworfen" and e.daten["befehl"] == "trennen" for e in a.ereignisse)
    # Gerätetausch ebenso
    a.steuerung.tausche_geraet(lambda: a.sim, "simulator")
    a.steuerung.schritt()
    assert any(
        e.art == "befehl_verworfen" and e.daten["befehl"] == "geraet_tauschen" for e in a.ereignisse
    )
    assert a.steuerung.momentaufnahme().verbindung is not None


def test_start_scheitert_beim_rücklesen_stoppweg_schaltet_ab(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        drehbuch=(GeneratorFehler(vorgang=-1, methode="starte_dauermessung", text="Start kaputt"),),
    )
    _start(a)
    status = _probe(a)
    assert (
        status.phase == PHASE_FEHLER and not status.ok and "Start kaputt" in (status.meldung or "")
    )
    # Ob ``Start`` angenommen wurde, ist offen: Generator aus, Fenster und Stop-Recht bleiben
    assert _generator_aus(a) and a.sim.anregung_phase is not None
    assert a.steuerung.momentaufnahme().probe_aktiv
    _stopp(a)
    assert _generator_aus(a) and a.sim.anregung_phase is None
    assert not a.steuerung.momentaufnahme().probe_aktiv


def test_zeitlimit_im_stopp_wird_nie_verschluckt_gerät_unklar_mit_alarm(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        drehbuch=(LangsamerAufruf(vorgang=-1, methode="stoppe_anregung", dauer_s=100.0),),
    )
    _start(a)
    _stopp(a)
    stand = a.steuerung.momentaufnahme()
    assert stand.probe.phase == PHASE_UNKLAR and not stand.probe.ok
    assert stand.durchgang is DurchgangZustand.GERAET_UNKLAR and stand.geraet_verloren
    assert any(e.art == "probe_alarm" for e in a.ereignisse)
    assert "hängt" in (stand.probe.meldung or "")
    # Das Gerät wird danach nicht mehr angesprochen (kein weiterer Anregungsaufruf)
    vorher = len(a.sim.aufrufe)
    a.steuerung.probe_stopp()
    a.steuerung.schritt()
    assert len(a.sim.aufrufe) == vorher


def test_zeitlimit_im_takt_wird_nie_verschluckt(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        drehbuch=(LangsamerAufruf(vorgang=-1, methode="lies_aussteuerung", dauer_s=100.0),),
    )
    _start(a)
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    stand = a.steuerung.momentaufnahme()
    assert stand.probe.phase == PHASE_UNKLAR
    assert stand.durchgang is DurchgangZustand.GERAET_UNKLAR
    assert any(e.art == "probe_alarm" for e in a.ereignisse)
    # Zurückgekehrt, nur zu langsam: einmal Stop und Abschalten (Nutzerentscheid 2026-12-24)
    assert a.sim.aufgerufene_methoden().count("stoppe_anregung") == 1
    assert a.sim._modell.werte["generator.signalausgabe_ein"] is False
    assert "als aus gelesen" in (stand.probe.meldung or "")


def test_echter_haenger_im_takt_bleibt_ohne_abschaltversuch(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        drehbuch=(HaengenderAufruf(vorgang=-1, methode="lies_aussteuerung", max_echtzeit_s=0.01),),
    )
    _start(a)
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().probe.phase == PHASE_UNKLAR
    assert a.sim.aufgerufene_methoden()[-1] == "lies_aussteuerung"
    assert any(e.art == "probe_alarm" for e in a.ereignisse)


# --- Sperren gegen andere Befehle ------------------------------------------------------------


def test_waehrend_der_probe_sind_durchgang_und_einstellungen_gesperrt(tmp_path: Path) -> None:
    ordner = tmp_path / "ablauf"
    ordner.mkdir()
    a = aufbau(
        tmp_path,
        [messung(ordner, "M1")],
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=GRENZE_V),
        probe_haken=_haken(),
        build=SAUBER,
        sim_konfiguration=SimulatorKonfiguration(generatoren_an=False),
    )
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    a.steuerung.setze_probe_messpunkt(1)
    _start(a)
    a.starte()
    a.steuerung.schritt()
    assert a.steuerung.zustand is DurchgangZustand.BEREIT
    assert any(e.art == "befehl_verworfen" and e.daten["befehl"] == "start" for e in a.ereignisse)
    a.steuerung.setze_einstellungen({"fft.linien": 1600})
    a.steuerung.schritt()
    ergebnis = a.steuerung.momentaufnahme().einstellungen_ergebnis
    assert ergebnis is not None and ergebnis.status == "abgelehnt"
    assert "Probe-Anregung" in (ergebnis.meldung or "")
    a.steuerung.lies_einstellungen()
    a.steuerung.schritt()
    lesung = a.steuerung.momentaufnahme().einstellungen_lesung
    assert lesung is not None and not lesung.ok and "Probe-Anregung" in (lesung.meldung or "")
    assert not any(n == "starte_scan" for n, _ in a.sim.aufrufe)
    _stopp(a)


def test_trennen_stoppt_die_probe_zuerst(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    _start(a)
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().verbindung is None
    assert _generator_aus(a) and a.sim.anregung_phase is None
    namen = [n for n, _ in a.sim.aufrufe]
    assert namen.index("stoppe_anregung") < len(namen) - 1 - namen[::-1].index("trenne")
    assert _probe(a).phase == PHASE_BEENDET or _probe(a).phase == PHASE_AUS_NACH_NEU


PHASE_AUS_NACH_NEU = "aus"  # nach dem Trennen ist der Status der Verbindung vergessen


def test_geraetetausch_stoppt_die_probe_zuerst(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    _start(a)
    erstes = a.sim
    a.steuerung.tausche_geraet(lambda: erstes, "simulator")
    a.steuerung.schritt()
    assert _generator_aus(a) and a.sim.anregung_phase is None
    assert "stoppe_anregung" in [n for n, _ in a.sim.aufrufe]


def test_interner_fehler_bei_aktiver_probe_stoppt_best_effort_und_alarmiert(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _bereit(tmp_path)
    _start(a)

    def kaputt() -> None:
        raise RuntimeError("interner Fehler")

    monkeypatch.setattr(a.steuerung, "_probe_takt", kaputt)
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().interner_fehler is not None
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert _generator_aus(a) and a.sim.anregung_phase is None


# --- Geräte-Thread: jeder Austritt schaltet ab -----------------------------------------------


def _warte(bedingung, timeout_s: float = 5.0) -> None:  # type: ignore[no-untyped-def]
    ende = time.monotonic() + timeout_s
    while time.monotonic() < ende:
        if bedingung():
            return
        time.sleep(0.005)
    raise AssertionError("Bedingung im Geräte-Thread nicht erreicht")


def test_ende_des_geraete_threads_schaltet_die_probe_ab(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    a.steuerung.starte_thread()
    try:
        nummer = a.steuerung.probe_start(_auftrag(), amplitude_max_v=GRENZE_V)
        _warte(lambda: a.steuerung.momentaufnahme().probe_befehle_fertig >= nummer)
        assert a.steuerung.momentaufnahme().probe.phase == PHASE_AUSGABE
        assert a.sim.lies_generator().signalausgabe_ein is True
    finally:
        assert a.steuerung.beende_thread(5.0)
    assert _generator_aus(a) and a.sim.anregung_phase is None
    assert not threading.enumerate() or all(t.name != "ldv-geraet" for t in threading.enumerate())


# --- ProbeLauf direkt ------------------------------------------------------------------------


def test_probelauf_hat_keine_eigene_ausgabe_ohne_zustandsmaschine(tmp_path: Path) -> None:
    """``ProbeLauf`` hat keinen Weg zum Generator außer über ``Anregung.starte``."""
    a = _bereit(tmp_path)
    uhr = Testuhr()
    lauf = ProbeLauf(
        uhr=uhr, aufruf=lambda n, f: f(), alarm=lambda t: None, poll_s=0.5, stop_frist_s=10.0
    )
    status = lauf.starte(
        a.sim,
        _auftrag(),
        anfrage=1,
        messpunkt=1,
        amplitude_max_eingabe_v=None,
        konfig_max_v=GRENZE_V,
        haken=_haken(),
    )
    assert status.phase == PHASE_GESPERRT and status.code == CODE_AMPLITUDE_MAX
    assert lauf.zustand is AnregungsZustand.AUS
    assert _anregungsaufrufe(a) == []


def test_simulator_aussteuerung_nur_bei_ausgabe_und_konfigurationsvalidierung(
    tmp_path: Path,
) -> None:
    a = _bereit(tmp_path)
    assert a.sim.lies_aussteuerung().pegel_prozent == (0.0, 0.0, 0.0)  # keine Ausgabe
    _start(a)
    assert a.sim.lies_aussteuerung().pegel_prozent == (35.0, 20.0, 20.0)
    _stopp(a)
    assert a.sim.lies_aussteuerung().pegel_prozent == (0.0, 0.0, 0.0)
    for schlecht in ((float("nan"),), (-1.0,)):
        with pytest.raises(ValueError, match="aussteuerung_prozent"):
            SimulatorKonfiguration(aussteuerung_prozent=schlecht)


# --- Korrekturpaket K-M9 ---------------------------------------------------------------------


def test_verbinden_bei_aktiver_probe_wird_verworfen(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    _start(a)
    a.steuerung.verbinde()
    a.steuerung.schritt()
    assert any(
        e.art == "befehl_verworfen" and e.daten["befehl"] == "verbinden" for e in a.ereignisse
    )
    assert "verbinde" not in [n for n, _ in a.sim.aufrufe][-3:]
    assert _probe(a).phase == PHASE_AUSGABE
    _stopp(a)


def test_lade_set_abgelehnt_behaelt_messpunkt_und_einstellungsflag(tmp_path: Path) -> None:
    a = _bereit(tmp_path, messpunkt=2)
    _start(a)  # Probe aktiv: .set laden ist abgelehnt (keine Ruhe)
    a.steuerung.lade_set(str(tmp_path / "x.set"))
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().probe_messpunkt == 2
    _stopp(a)
    assert a.steuerung.probe_moeglich().moeglich  # Einstellungsflag blieb erhalten
