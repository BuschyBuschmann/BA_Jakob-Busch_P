"""A5-3 (ADR-051): Anregung im Messweg des Skripts gegen den Simulator.

Der Simulator steht für die echte PSV. Nichts davon ist am Gerät bestätigt: Das Modell, dass
``ScanEx`` den aktiven Generator selbst startet und am Scanende abschaltet, ist eine Annahme
([HB] 8-3).
"""

from __future__ import annotations

import contextlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

import pytest
from skript_hilfen import Fabrik, messdaten, set_datei, skript_datei, sperrdatei

from ldv_automation.ablauf.freigabe import FreigabeAbgelehnt
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import GeraeteFehler
from ldv_automation.geraet.simulator import (
    GeneratorBleibtAn,
    GeneratorFehler,
    Simulator,
    SimulatorKonfiguration,
    StartFehler,
)
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import (
    DurchgangFehlgeschlagen,
    GeraetUnklar,
    SkriptFreigabe,
    SkriptSitzung,
    an,
)
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

SAUBER = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=False, quelle="test")
ANREGUNG = {"generator.amplitude_v": 2.0, "generator.offset_v": 0.0}
FREI = SkriptFreigabe(aufbau_geprueft=True, anregung_erlaubt=True, anregung_amplitude_max_v=5.0)
OHNE = SkriptFreigabe(aufbau_geprueft=True)


def _huelle(tmp_path: Path, **sim: object) -> tuple[SkriptSitzung, Sitzung, Fabrik]:
    uhr = Testuhr()
    sim.setdefault("konfiguration", SimulatorKonfiguration(generatoren_an=False))
    fabrik = Fabrik(uhr, **sim)
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=Betriebsart.MESSEN,
        messen_start=True,
        uhr=uhr,
        build_info=SAUBER,
        messdaten_wurzel=messdaten(tmp_path),
        betriebssperre=Betriebssperre(
            sperrdatei(tmp_path), ART_SKRIPT, str(skript_datei(tmp_path))
        ),
    )
    huelle = an(
        sitzung, synchron=True, simulator=False, uhr=uhr, skript_pfad=skript_datei(tmp_path)
    )
    return huelle, sitzung, fabrik


def _sim(fabrik: Fabrik) -> Simulator:
    return fabrik.erzeugt[-1]


def _aufrufe(fabrik: Fabrik) -> tuple[str, ...]:
    return tuple(a for g in fabrik.erzeugt for a in g.aufgerufene_methoden())


def _scans(fabrik: Fabrik) -> int:
    return _aufrufe(fabrik).count("starte_scan")


def _generator_aus(sim: Simulator) -> bool:
    return sim._modell.werte["generator.signalausgabe_ein"] is False


def _messung(
    s: SkriptSitzung, tmp_path: Path, parameter: Mapping[str, object], **kw: object
) -> None:
    s.messung("M1", set_datei(tmp_path), parameter=dict(parameter), zeitlimit_s=60.0, **kw)  # type: ignore[arg-type]


def test_messung_mit_anregung_misst_und_schaltet_ab(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, dict(ANREGUNG, **{"generator.signalform": "Sine"}))
        bericht = s.messen(freigabe=FREI)
    assert bericht.vollstaendig and _scans(fabrik) == 1
    aufrufe = _aufrufe(fabrik)
    # Reihenfolge: erst Load, dann Anregung schreiben, dann Scan; danach Nachlauf
    assert aufrufe.index("lade_einstellungen") < aufrufe.index("schreibe_generator")
    assert aufrufe.index("schreibe_generator") < aufrufe.index("starte_scan")
    assert aufrufe.index("lies_generator") < aufrufe.index("starte_scan")
    assert aufrufe.index("starte_scan") < len(aufrufe) - aufrufe[::-1].index("lies_generator")
    # Sicherheitsinvariante: der Messweg schaltet den Generator nie selbst ein
    assert "schalte_signalausgabe" not in aufrufe or all(
        a[1] != (True,)
        for g in fabrik.erzeugt
        for a in g._aufrufe
        if a[0] == "schalte_signalausgabe"
    )
    assert "starte_dauermessung" not in aufrufe
    assert _generator_aus(_sim(fabrik))
    feld = bericht.lese_messprotokolle()[0]["messanregung"]
    assert isinstance(feld, dict)
    assert feld["grenze_v"] == 5.0 and feld["obergrenze_v"] == 10.0
    assert isinstance(feld["nachlauf"], dict) and feld["nachlauf"]["ok"] is True
    freigabe = bericht.lese_messprotokolle()[0]["skript_freigabe"]
    assert isinstance(freigabe, dict) and freigabe["anregung_erlaubt"] is True
    assert freigabe["anregung_amplitude_max_v"] == 5.0


def test_messung_ohne_anregung_bleibt_unveraendert(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, {})
        bericht = s.messen(freigabe=FREI)
    assert bericht.vollstaendig and _scans(fabrik) == 1
    aufrufe = _aufrufe(fabrik)
    assert "schreibe_generator" not in aufrufe and "oeffne_anregungsfenster" not in aufrufe
    assert "messanregung" not in bericht.lese_messprotokolle()[0]


@pytest.mark.parametrize(
    "freigabe, parameter, text",
    [
        (OHNE, ANREGUNG, "anregung_erlaubt"),
        (FREI, {"generator.amplitude_v": 5.5, "generator.offset_v": 0.0}, "Grenze"),
        (FREI, {"generator.amplitude_v": 4.0, "generator.offset_v": 1.5}, "Grenze"),
        (FREI, {"generator.amplitude_v": 4.0, "generator.offset_v": -1.5}, "Grenze"),
        (FREI, {"generator.amplitude_v": 2.0}, "generator.offset_v"),
        (FREI, {"generator.offset_v": 0.0}, "generator.amplitude_v"),
    ],
    ids=[
        "nicht_erklaert",
        "amplitude_hoch",
        "summe_plus",
        "summe_minus",
        "ohne_offset",
        "ohne_amp",
    ],
)
def test_unzulaessige_anregung_wird_vor_dem_geraet_verweigert(
    tmp_path: Path, freigabe: SkriptFreigabe, parameter: dict[str, object], text: str
) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, parameter)
        with pytest.raises(FreigabeAbgelehnt, match=text):
            s.messen(freigabe=freigabe, streng=False)
    assert _scans(fabrik) == 0
    aufrufe = _aufrufe(fabrik)
    assert "schreibe_generator" not in aufrufe and "oeffne_anregungsfenster" not in aufrufe
    assert all(_generator_aus(g) for g in fabrik.erzeugt)


def test_amplitude_plus_offset_genau_an_der_grenze_ist_zulaessig(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, {"generator.amplitude_v": 4.0, "generator.offset_v": -1.0})
        bericht = s.messen(freigabe=FREI)
    assert bericht.vollstaendig and _scans(fabrik) == 1


def test_set_ueberschreibt_die_anregung_nicht(tmp_path: Path) -> None:
    """Der Simulator setzt den Generator beim Laden zurück: Anregung wird erst danach gesetzt."""
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, {"generator.amplitude_v": 3.0, "generator.offset_v": 0.5})
        bericht = s.messen(freigabe=FREI)
    assert bericht.vollstaendig
    assert _aufrufe(fabrik).count("schreibe_generator") == 1
    werte = _sim(fabrik)._modell.werte
    assert werte["generator.amplitude_v"] == 3.0 and werte["generator.offset_v"] == 0.5
    assert werte["generator.aktiv"] is True  # Folge F3: bleibt nach der Messung aktiv


def test_generator_laeuft_schon_verweigert_den_scan(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        # die Messung lädt die .set; der Simulator setzt den Generator zurück. Die Ausgabe
        # läuft deshalb erst nach dem Laden (Fremdquelle).
        sim = _sim(fabrik)
        original = sim.lade_einstellungen

        def laden_mit_laufendem_generator(pfad: str) -> None:
            original(pfad)
            sim._modell.werte["generator.signalausgabe_ein"] = True

        sim.lade_einstellungen = laden_mit_laufendem_generator  # type: ignore[method-assign]
        bericht = s.messen(freigabe=FREI, streng=False)
    assert not bericht.vollstaendig and _scans(fabrik) == 0


def test_generator_dauerhaft_nicht_lesbar_ist_geraet_unklar(tmp_path: Path) -> None:
    """Auch der Nachlauf kann „aus“ nicht bestätigen: fail-closed GERAET_UNKLAR, nie ein Scan."""
    huelle, _, fabrik = _huelle(
        tmp_path, drehbuch=(GeneratorFehler(vorgang=0, methode="lies_generator"),)
    )
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        with pytest.raises(GeraetUnklar):
            s.messen(freigabe=FREI, streng=False)
    assert _scans(fabrik) == 0


def test_generator_einmal_nicht_lesbar_verweigert_den_scan(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(
        tmp_path, drehbuch=(GeneratorFehler(vorgang=0, methode="lies_generator", haeufigkeit=1),)
    )
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        bericht = s.messen(freigabe=FREI, streng=False)
    assert not bericht.vollstaendig and _scans(fabrik) == 0
    assert _generator_aus(_sim(fabrik)) and _sim(fabrik).anregung_phase is None


def test_scan_start_fehler_schaltet_ab_und_schliesst_das_fenster(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(
        tmp_path, drehbuch=(StartFehler(text="Start scheitert", vorgang=0),)
    )
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        bericht = s.messen(freigabe=FREI, streng=False)
    assert not bericht.vollstaendig
    sim = _sim(fabrik)
    assert _generator_aus(sim)
    assert sim.anregung_phase is None


def test_generator_bleibt_an_ist_geraet_unklar_mit_alarm(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        with pytest.raises(GeraetUnklar) as info:
            s.messen(freigabe=FREI, streng=False)
    assert _sim(fabrik)._modell.werte["generator.signalausgabe_ein"] is True
    assert info.value.bericht.ordner is not None
    ereignisse = (info.value.bericht.ordner / "durchgang.ereignisse.jsonl").read_text("utf-8")
    assert "messanregung_alarm" in ereignisse


def test_zeitlimit_stoppt_und_schaltet_den_generator_ab(tmp_path: Path) -> None:
    from ldv_automation.geraet.simulator import Haenger

    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), parameter=dict(ANREGUNG), zeitlimit_s=5.0)
        bericht = s.messen(freigabe=FREI, streng=False)
    assert not bericht.vollstaendig
    sim = _sim(fabrik)
    assert "stoppe" in sim.aufgerufene_methoden()
    assert _generator_aus(sim) and sim.anregung_phase is None
    feld = bericht.lese_messprotokolle()[0]["messanregung"]
    assert isinstance(feld, dict) and feld["nachlauf"]["ok"] is True


def test_strg_c_im_scan_stoppt_und_schaltet_den_generator_ab(tmp_path: Path) -> None:
    """``KeyboardInterrupt`` mitten im Scan: Stop, Generator aus bestätigt, Fenster zu."""
    from ldv_automation.geraet.simulator import Haenger

    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    ereignisse: list[str] = []

    def unterbrechen(ereignis: object) -> None:
        ereignisse.append(type(ereignis).__name__)
        if len(_aufrufe(fabrik)) and "starte_scan" in _aufrufe(fabrik):
            raise KeyboardInterrupt

    with huelle as s:
        s.messung("M1", set_datei(tmp_path), parameter=dict(ANREGUNG), zeitlimit_s=600.0)
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, bei_ereignis=unterbrechen, streng=False)
    sim = _sim(fabrik)
    assert _scans(fabrik) == 1
    assert _generator_aus(sim) and sim.anregung_phase is None
    assert "stoppe" in sim.aufgerufene_methoden()


def test_interner_fehler_im_scan_schaltet_den_generator_ab(tmp_path: Path) -> None:
    """Ein unerwarteter Fehler (kein Gerätefehler) im Scanstart: Nachlauf läuft trotzdem."""
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt = sim.starte_scan

        def kaputt(zieldatei: str) -> None:
            echt(zieldatei)  # der Scan hat begonnen, der Generator läuft
            raise RuntimeError("Fehler im Aufrufer")

        sim.starte_scan = kaputt  # type: ignore[method-assign]
        with contextlib.suppress(Exception):  # Ergebnis nebensächlich: abgebrochen oder unklar
            s.messen(freigabe=FREI, streng=False)
    assert _generator_aus(sim) and sim.anregung_phase is None


def test_keyboardinterrupt_beim_scanstart_schaltet_den_generator_ab(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt = sim.starte_scan

        def unterbrochen(zieldatei: str) -> None:
            echt(zieldatei)
            raise KeyboardInterrupt

        sim.starte_scan = unterbrochen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
    assert _generator_aus(sim) and sim.anregung_phase is None
    assert "stoppe" in sim.aufgerufene_methoden()


def test_aktiv_bleibt_nach_der_messung_und_sperrt_eine_folgemessung_ohne_set(
    tmp_path: Path,
) -> None:
    """Folge F3 (fail-closed): ``Generator.Active`` bleibt True; ohne ``.set`` und ohne Anregung
    verweigert die nächste Messung den Scan (die ``.set`` würde den Generator zurücksetzen)."""
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        s.messung("M2", None, zeitlimit_s=60.0)
        with pytest.raises(DurchgangFehlgeschlagen):
            s.messen(freigabe=FREI)
    assert _scans(fabrik) == 1  # nur M1
    assert _sim(fabrik)._modell.werte["generator.aktiv"] is True
    assert _generator_aus(_sim(fabrik))


# --- A5-3-KORR: Zustandsprüfung vor dem Anregungs-Nachlauf, Strg+C im Synchron-Modus ------


def _befehl_im_scan(tmp_path: Path, befehl: str) -> tuple[Fabrik, Sitzung, dict[str, object], Path]:
    """Sendet während der Scan-Phase ``trenne``/``tausche`` und merkt sich den Stand danach."""
    from ldv_automation.geraet.simulator import Haenger

    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    stand: dict[str, object] = {"gesendet": False, "ereignisse": []}

    def beobachte(ereignis: Any) -> None:
        stand["ereignisse"].append((ereignis.art, dict(ereignis.daten)))  # type: ignore[attr-defined]

    with huelle as s:
        s.messung("M1", set_datei(tmp_path), parameter=dict(ANREGUNG), zeitlimit_s=600.0)
        sim = _sim(fabrik)
        echt = sim.zustand

        def zustand_mit_befehl() -> Any:
            # Abfrage der Scan-Phase: einmal den Befehl einreihen (Geräte-Thread-Ersatz)
            if "starte_scan" in _aufrufe(fabrik) and not stand["gesendet"]:
                stand["gesendet"] = True
                if befehl == "trennen":
                    sitzung.steuerung.trenne()
                else:
                    sitzung.steuerung.tausche_geraet(lambda: sim, "simulator")
            elif stand["gesendet"] and "danach" not in stand:
                # erste Abfrage nach dem Befehl: er ist verarbeitet, der Scan läuft noch
                st = sitzung.steuerung
                stand["danach"] = (
                    "stoppe" in _aufrufe(fabrik),
                    st._messanregung is not None,
                    st.zustand.value,
                )
            return echt()

        sim.zustand = zustand_mit_befehl  # type: ignore[method-assign]
        with contextlib.suppress(Exception):
            s.messen(freigabe=FREI, bei_ereignis=beobachte, streng=False)
    return fabrik, sitzung, stand, tmp_path


@pytest.mark.parametrize("befehl", ["trennen", "tausche"])
def test_geraetewechsel_waehrend_der_messung_laesst_scan_und_fenster_unberuehrt(
    tmp_path: Path, befehl: str
) -> None:
    """MAJOR-1: Zustandsprüfung vor dem Nachlauf; der Befehl wird verworfen, der Scan läuft."""
    _, _, stand, _ = _befehl_im_scan(tmp_path, befehl)
    assert stand["gesendet"] is True
    stop_gesendet, fenster_offen, zustand = cast("tuple[bool, bool, str]", stand["danach"])
    assert stop_gesendet is False  # kein Stop durch den Nachlauf des Befehls
    assert fenster_offen is True  # Anregungsfenster bleibt offen
    assert zustand == "laeuft"
    nach_befehl = "geraet_tauschen" if befehl == "tausche" else "trennen"
    assert ("befehl_verworfen", nach_befehl) in [
        (art, daten.get("befehl"))
        for art, daten in stand["ereignisse"]  # type: ignore[attr-defined]
    ]


def test_strg_c_im_synchron_modus_mit_nicht_abschaltbarem_generator_ist_geraet_unklar(
    tmp_path: Path,
) -> None:
    """MAJOR-2: Nachlauf nach KeyboardInterrupt, Generator nicht als aus bestätigt."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt = sim.starte_scan

        def unterbrochen(zieldatei: str) -> None:
            echt(zieldatei)
            raise KeyboardInterrupt

        sim.starte_scan = unterbrochen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert sitzung.steuerung.zustand.value == "geraet_unklar"
    assert sim._modell.werte["generator.signalausgabe_ein"] is True


# --- A5-3-KORR2: Strg+C im bereits laufenden Nachlauf ---------------------------------------


def _strg_c_im_ersten_lesen_nach_scan(tmp_path: Path) -> tuple[Simulator, Sitzung, Path, list[Any]]:
    """Synchron, Generator bleibt an; erstes ``lies_generator`` nach ``starte_scan`` unterbricht."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    ordner: list[Any] = []
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt = sim.lies_generator
        zaehler = {"n": 0}

        def unterbrochen() -> Any:
            if "starte_scan" in _aufrufe(fabrik):
                zaehler["n"] += 1
                if zaehler["n"] == 1:
                    raise KeyboardInterrupt
            return echt()

        sim.lies_generator = unterbrochen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        ordner.append(sitzung.steuerung.zustand.value)
    return sim, sitzung, tmp_path, ordner


def _ereignisse(tmp_path: Path) -> str:
    return next(iter(tmp_path.rglob("durchgang.ereignisse.jsonl"))).read_text("utf-8")


def _protokolle(tmp_path: Path) -> list[dict[str, Any]]:
    import json

    return [json.loads(p.read_text("utf-8")) for p in sorted(tmp_path.rglob("*.protokoll.json"))]


def test_strg_c_im_abschluss_nachlauf_ist_geraet_unklar(tmp_path: Path) -> None:
    """KORR2 A: erste Unterbrechung im laufenden Nachlauf, Generator nicht als aus bestätigt."""
    sim, _, _, zustand = _strg_c_im_ersten_lesen_nach_scan(tmp_path)
    assert zustand == ["geraet_unklar"]
    assert sim._modell.werte["generator.signalausgabe_ein"] is True
    protokolle = _protokolle(tmp_path)
    assert len(protokolle) == 1
    p = protokolle[0]
    assert p["status"] != "fertig"
    assert p["status"] == "fehler"
    nachlauf = p["messanregung"]["nachlauf"]
    assert nachlauf["ok"] is False and nachlauf["generator_aus_gelesen"] is False
    ereignisse = _ereignisse(tmp_path)
    assert ereignisse.count("messanregung_alarm") == 1


def test_strg_c_im_nachlauf_nach_scanfehler_ist_geraet_unklar(tmp_path: Path) -> None:
    """KORR2: Unterbrechung im Nachlauf von ``_messung_fehler``; Alarm genau einmal."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt_scan, echt_lesen = sim.starte_scan, sim.lies_generator
        stand = {"fehler": False, "n": 0}

        def scan_kaputt(zieldatei: str) -> None:
            echt_scan(zieldatei)
            stand["fehler"] = True
            raise GeraeteFehler("Scanstart fehlgeschlagen", methode="starte_scan")

        def lesen() -> Any:
            if stand["fehler"]:
                stand["n"] += 1
                if stand["n"] == 1:
                    raise KeyboardInterrupt
            return echt_lesen()

        sim.starte_scan = scan_kaputt  # type: ignore[method-assign]
        sim.lies_generator = lesen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert sitzung.steuerung.zustand.value == "geraet_unklar"
    p = _protokolle(tmp_path)[0]
    assert p["status"] == "fehler"
    assert p["messanregung"]["nachlauf"]["ok"] is False
    ereignisse = _ereignisse(tmp_path)
    assert ereignisse.count("messanregung_alarm") == 1


def test_strg_c_im_nachlauf_mit_bestaetigtem_aus_ist_kein_geraet_unklar(
    tmp_path: Path,
) -> None:
    """KORR2 B: Unterbrechung im Nachlauf, Generator danach als aus bestätigt: Text stimmt."""
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt, echt_scan = sim.lies_generator, sim.starte_scan
        stand = {"scan": False, "n": 0}

        def scan(zieldatei: str) -> None:
            echt_scan(zieldatei)
            stand["scan"] = True
            raise KeyboardInterrupt  # erste Unterbrechung: der Nachlauf beginnt

        def lesen() -> Any:
            if stand["scan"]:
                stand["n"] += 1
                if stand["n"] == 1:
                    raise KeyboardInterrupt  # zweite Unterbrechung im Nachlauf
            return echt()

        sim.starte_scan = scan  # type: ignore[method-assign]
        sim.lies_generator = lesen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert sitzung.steuerung.zustand.value != "geraet_unklar"
    assert _generator_aus(sim)
    ereignisse = _ereignisse(tmp_path)
    assert "nicht als aus bestätigt" not in ereignisse
    assert "messanregung_alarm" not in ereignisse


# --- A5-3-KORR3: Nachlauf-Kennung gilt nur für die unmittelbar weitergereichte Unterbrechung ---


def _erste_messung_interner_fehler_mit_strg_c_im_nachlauf(
    tmp_path: Path, huelle: SkriptSitzung, fabrik: Fabrik
) -> None:
    """Messung 1: interner Fehler im Scan, Strg+C im Nachlauf (Generator bleibt an), getrennt."""
    from ldv_automation.geraet.simulator import Haenger

    with contextlib.suppress(Exception):  # die erste Messung ist hier nur Vorbereitung
        _messung(huelle, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt_scan, echt_lesen = sim.starte_scan, sim.lies_generator
        stand = {"fehler": False, "n": 0}

        def scan_kaputt(zieldatei: str) -> None:
            echt_scan(zieldatei)
            stand["fehler"] = True
            raise RuntimeError("Fehler im Aufrufer")  # interner Fehler (kein Gerätefehler)

        def lesen() -> Any:
            if stand["fehler"]:
                stand["n"] += 1
                if stand["n"] == 1:
                    raise KeyboardInterrupt  # Strg+C im Nachlauf
            return echt_lesen()

        sim.starte_scan = scan_kaputt  # type: ignore[method-assign]
        sim.lies_generator = lesen  # type: ignore[method-assign]
        huelle.messen(freigabe=FREI, streng=False)
    fabrik.sim["drehbuch"] = (Haenger(vorgang=0),)  # zweite Messung: der Scan endet nie


@pytest.mark.parametrize("mit_anregung", [False, True])
def test_veraltete_nachlauf_kennung_unterdrueckt_den_stop_einer_spaeteren_messung_nicht(
    tmp_path: Path, mit_anregung: bool
) -> None:
    """KORR3 K1: eine geschluckte Nachlauf-Unterbrechung darf die nächste Messung nicht berühren."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    with huelle as s:
        _erste_messung_interner_fehler_mit_strg_c_im_nachlauf(tmp_path, s, fabrik)
        st = sitzung.steuerung
        assert st._nachlauf_unterbrochen is False and st._nachlauf_offen is None  # geschluckt
        sitzung.trenne()
        sitzung.steuerung.bis_ruhe()
        assert sitzung.steuerung.zustand.value in ("bereit", "beendet")
        sitzung.verbinde()
        sitzung.steuerung.bis_ruhe()
        s.messung(
            "M2",
            set_datei(tmp_path),
            parameter=dict(ANREGUNG if mit_anregung else {}),
            zeitlimit_s=600.0,
        )
        sim2 = _sim(fabrik)
        echt = sim2.zustand
        stand = {"n": 0}

        def unterbrechen() -> Any:
            if "starte_scan" in sim2.aufgerufene_methoden():
                stand["n"] += 1
                if stand["n"] == 2:
                    raise KeyboardInterrupt  # Strg+C im Scan der zweiten Messung
            return echt()

        sim2.zustand = unterbrechen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        zustand = sitzung.steuerung.zustand.value
    assert sim2.aufgerufene_methoden().count("stoppe") == 1
    assert zustand != "geraet_unklar"
    assert _generator_aus(sim2)
    protokolle = _protokolle(tmp_path)
    assert protokolle[-1]["status"] == "abgebrochen"
    assert "Fehler im Aufrufer" not in _ereignisse_alle(tmp_path).split("M2")[-1]


def _ereignisse_alle(tmp_path: Path) -> str:
    return "".join(
        p.read_text("utf-8") for p in sorted(tmp_path.rglob("durchgang.ereignisse.jsonl"))
    )


def test_zweite_unterbrechung_im_nachlauf_bei_weiterlaufendem_generator_ist_geraet_unklar(
    tmp_path: Path,
) -> None:
    """KORR3 (a): Strg+C im Scan, zweites Strg+C im Nachlauf, Generator nicht aus: unklar."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt_scan, echt_lesen = sim.starte_scan, sim.lies_generator
        stand = {"scan": False, "n": 0}

        def scan(zieldatei: str) -> None:
            echt_scan(zieldatei)
            stand["scan"] = True
            raise KeyboardInterrupt  # erste Unterbrechung: der Nachlauf beginnt

        def lesen() -> Any:
            if stand["scan"]:
                stand["n"] += 1
                if stand["n"] == 1:
                    raise KeyboardInterrupt  # zweite Unterbrechung im Nachlauf
            return echt_lesen()

        sim.starte_scan = scan  # type: ignore[method-assign]
        sim.lies_generator = lesen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert sitzung.steuerung.zustand.value == "geraet_unklar"
    assert sim._modell.werte["generator.signalausgabe_ein"] is True
    assert _protokolle(tmp_path)[0]["status"] == "fehler"


def test_unbekannter_abbruch_im_nachlauf_ist_fail_closed_geraet_unklar(tmp_path: Path) -> None:
    """KORR3 (b): Unterbrechung, bevor der Nachlauf seinen Stand festhalten konnte: unklar."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=0),))
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt_scan = sim.starte_scan

        def scan(zieldatei: str) -> None:
            echt_scan(zieldatei)
            raise KeyboardInterrupt  # erste Unterbrechung: der Nachlauf beginnt

        sim.starte_scan = scan  # type: ignore[method-assign]
        st = sitzung.steuerung
        echt_melde = st._melde
        gestoert = {"einmal": True}

        def melde(art: str, text: str, **daten: object) -> None:
            if art == "messanregung_alarm" and gestoert["einmal"]:
                gestoert["einmal"] = False
                raise KeyboardInterrupt  # vor dem Festhalten der Kennung
            echt_melde(art, text, **daten)

        st._melde = melde  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert st.zustand.value == "geraet_unklar"
    assert "Generator nicht als aus bestätigt" in _ereignisse(tmp_path)


def test_beende_messanregung_setzt_eine_veraltete_kennung_zurueck(tmp_path: Path) -> None:
    """KORR3 (c): Der Nachlauf beginnt ohne Kennung früherer Arbeit und endet ohne neue."""
    huelle, sitzung, fabrik = _huelle(tmp_path)
    st = sitzung.steuerung
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt = sim.zustand
        gesetzt = {"ja": False}

        def zustand() -> Any:
            if "starte_scan" in _aufrufe(fabrik) and not gesetzt["ja"]:
                gesetzt["ja"] = True
                st._nachlauf_unterbrochen, st._nachlauf_offen = True, "alt"  # veraltet
            return echt()

        sim.zustand = zustand  # type: ignore[method-assign]
        bericht = s.messen(freigabe=FREI, streng=False)
        assert gesetzt["ja"] and bericht.vollstaendig
        assert st._nachlauf_unterbrochen is False and st._nachlauf_offen is None  # vor dem Trennen


def test_neuer_durchgang_beginnt_ohne_veraltete_kennung(tmp_path: Path) -> None:
    """KORR3: Beginn des Durchgangs löscht eine veraltete Kennung (sichtbar schon im Scan)."""
    huelle, sitzung, fabrik = _huelle(tmp_path)
    st = sitzung.steuerung
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        st._nachlauf_unterbrochen, st._nachlauf_offen = True, "alt"
        sim = _sim(fabrik)
        echt = sim.zustand
        im_scan: list[tuple[bool, str | None]] = []

        def zustand() -> Any:
            if "starte_scan" in _aufrufe(fabrik) and not im_scan:
                im_scan.append((st._nachlauf_unterbrochen, st._nachlauf_offen))
            return echt()

        sim.zustand = zustand  # type: ignore[method-assign]
        s.messen(freigabe=FREI, streng=False)
    assert im_scan == [(False, None)]


# --- NACHB-1: die drei Löschstellen der Nachlauf-Kennung einzeln ----------------------------------


def _beende_setzt_kennung_und_wirft(st: Any) -> Any:
    """Ersatz für ``_beende_messanregung``: setzt die Kennung wie der Nachlauf, dann Abbruch."""

    def beende(_aktiv: Any) -> str | None:
        st._nachlauf_unterbrochen, st._nachlauf_offen = True, "alt"
        raise KeyboardInterrupt

    return beende


def test_notstopp_loescht_die_kennung_wenn_beenden_scheitert(tmp_path: Path) -> None:
    """``_messanregung_notstopp`` (Ende des Geräte-Threads) löscht die Kennung im ``except``."""
    huelle, sitzung, _ = _huelle(tmp_path)
    st = sitzung.steuerung
    with huelle:
        st._beende_messanregung = _beende_setzt_kennung_und_wirft(st)  # type: ignore[method-assign]
        st._messanregung_notstopp()
        assert st._nachlauf_unterbrochen is False and st._nachlauf_offen is None


def test_vor_geraetewechsel_loescht_veraltete_kennung_zu_beginn(tmp_path: Path) -> None:
    """Ohne offene Anregung kehrt ``_beende_messanregung`` früh zurück: nur der Beginn löscht."""
    huelle, sitzung, _ = _huelle(tmp_path)
    st = sitzung.steuerung
    with huelle:
        assert st._messanregung is None
        st._nachlauf_unterbrochen, st._nachlauf_offen = True, "alt"
        st._messanregung_vor_geraetewechsel()
        assert st._nachlauf_unterbrochen is False and st._nachlauf_offen is None


def test_vor_geraetewechsel_loescht_die_kennung_wenn_beenden_scheitert(tmp_path: Path) -> None:
    """Die Kennung entsteht erst im Beenden; nur das ``except`` kann sie noch löschen."""
    huelle, sitzung, _ = _huelle(tmp_path)
    st = sitzung.steuerung
    with huelle:
        st._beende_messanregung = _beende_setzt_kennung_und_wirft(st)  # type: ignore[method-assign]
        st._messanregung_vor_geraetewechsel()
        assert st._nachlauf_unterbrochen is False and st._nachlauf_offen is None
