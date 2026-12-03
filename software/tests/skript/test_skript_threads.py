"""Thread-Pfad der Skriptschnittstelle (kurz): ``__exit__``, Strg+C, Timeout, Live-Eingriffe."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from skript_hilfen import GIT, Fabrik, messdaten, set_datei, sperrdatei

from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangErgebnis, DurchgangZustand
from ldv_automation.geraet.simulator import SimulatorKonfiguration, StartFehler
from ldv_automation.sitzung import Sitzung, SitzungsEreignis
from ldv_automation.skript import (
    Anlass,
    Durchgang,
    DurchgangFehlgeschlagen,
    FehlerPolitik,
    GeraetBelegt,
    PausenPolitik,
    Politik,
    SkriptFehler,
    SkriptTimeout,
    an,
)
from ldv_automation.sperre import ART_OBERFLAECHE, ART_SKRIPT, Betriebssperre, SperrZustand

#: Zwei Punkte à 0,05 s: Eine Messung dauert real etwa 0,1 bis 0,3 s (Abfragetakt 0,02 s).
SCHNELL = SimulatorKonfiguration(punkte_anzahl=2, punktdauer_s=0.05)
LANGSAM = SimulatorKonfiguration(punkte_anzahl=2, punktdauer_s=0.6)


def _huelle(  # type: ignore[no-untyped-def]
    tmp_path: Path, konfiguration: SimulatorKonfiguration = SCHNELL, **sim: object
):
    fabrik = Fabrik(None, konfiguration=konfiguration, **sim)  # Echtzeit
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        konfiguration=AblaufKonfiguration(poll_s=0.02),
        betriebssperre=Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "x.py"),
    )
    return an(sitzung, besitzt_threads=True, simulator=True), sitzung


def _warte_auf(bedingung, frist_s: float = 5.0) -> None:  # type: ignore[no-untyped-def]
    ende = time.monotonic() + frist_s
    while not bedingung():
        assert time.monotonic() < ende, "Bedingung nicht rechtzeitig erfüllt"
        time.sleep(0.005)


def test_with_startet_threads_verbindet_und_raeumt_am_ende_auf(tmp_path: Path) -> None:
    huelle, sitzung = _huelle(tmp_path)
    with huelle as s:
        assert sitzung.zustandsbild().verbunden
        assert sitzung.steuerung._thread is not None and sitzung.steuerung._thread.is_alive()
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Umsetzen")
        s.messung("M2", set_datei(tmp_path))
        bericht = s.messen(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN), timeout_s=20)
        assert bericht.vollstaendig and len(bericht.messdateien) == 2
    bild = sitzung.zustandsbild()
    assert not bild.verbunden and bild.sperre is not None and bild.sperre.zustand == "frei"
    assert sitzung.steuerung._thread is not None and not sitzung.steuerung._thread.is_alive()
    assert sitzung._waechter_thread is not None and not sitzung._waechter_thread.is_alive()


def test_exit_bricht_laufenden_durchgang_ab_und_trennt(tmp_path: Path) -> None:
    huelle, sitzung = _huelle(tmp_path, LANGSAM)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()
        _warte_auf(lambda: d.zustand is DurchgangZustand.LAEUFT)
    bild = sitzung.zustandsbild()
    assert bild.ergebnis is DurchgangErgebnis.ABGEBROCHEN and not bild.verbunden
    assert any(e.zustand == "wartend" for e in bild.eintraege)  # M2 nie gestartet
    assert sitzung._bsperre is not None and not sitzung._bsperre.haelt


def test_strg_c_in_warte_bricht_ab_und_reicht_weiter(tmp_path: Path) -> None:
    huelle, sitzung = _huelle(tmp_path, LANGSAM)
    with pytest.raises(KeyboardInterrupt), huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))

        def unterbrechen(ereignis: SitzungsEreignis) -> None:
            if ereignis.art == "eintrag_zustand":
                raise KeyboardInterrupt

        s.starte_messung().warte(bei_ereignis=unterbrechen, timeout_s=20)
    assert sitzung.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert sitzung._bsperre is not None and not sitzung._bsperre.haelt


def test_timeout_laesst_den_durchgang_weiterlaufen(tmp_path: Path) -> None:
    huelle, _ = _huelle(tmp_path, LANGSAM)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d = s.starte_messung()
        with pytest.raises(SkriptTimeout, match="läuft weiter"):
            d.warte(timeout_s=0.1)
        bericht = d.warte(timeout_s=20)  # derselbe Durchgang, nichts ging verloren
        assert bericht.vollstaendig


def test_live_pausieren_und_fortsetzen(tmp_path: Path) -> None:
    huelle, _ = _huelle(tmp_path, LANGSAM)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()
        _warte_auf(lambda: d.zustand is DurchgangZustand.LAEUFT)
        d.pausiere()
        with pytest.raises(SkriptTimeout):
            d.warte(timeout_s=3.0)  # erste Messung endet, dann steht der Durchgang
        assert d.zustand is DurchgangZustand.PAUSIERT
        d.setze_fort()
        bericht = d.warte(timeout_s=20)
        assert bericht.vollstaendig and len(bericht.messdateien) == 2


def test_verbindungsfehler_beim_betreten_raeumt_auf(tmp_path: Path) -> None:
    huelle, sitzung = _huelle(tmp_path, SimulatorKonfiguration(psv_laeuft=False))
    with pytest.raises(SkriptFehler, match="Verbinden fehlgeschlagen"):
        huelle.__enter__()
    assert sitzung.steuerung._thread is not None and not sitzung.steuerung._thread.is_alive()
    assert sitzung._bsperre is not None and not sitzung._bsperre.haelt


def test_belegte_sperre_verhindert_das_betreten_ohne_geraetezugriff(tmp_path: Path) -> None:
    oberflaeche = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    oberflaeche.halte()
    huelle, sitzung = _huelle(tmp_path)
    with pytest.raises(GeraetBelegt) as fehler:
        huelle.__enter__()
    assert fehler.value.stand.zustand is SperrZustand.FREMD
    assert "Oberfläche ist verbunden" in str(fehler.value)
    assert not sitzung.zustandsbild().verbunden
    assert sitzung.steuerung._thread is not None and not sitzung.steuerung._thread.is_alive()
    oberflaeche.gib_frei()


def test_nicht_beendete_threads_werden_gemeldet(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    echt = sitzung.beende_threads
    monkeypatch.setattr(sitzung, "beende_threads", lambda *a, **k: (echt(), False)[1])
    with huelle:
        pass
    assert "Thread endete nicht rechtzeitig" in capsys.readouterr().err


def test_durchgang_fehlgeschlagen_beim_beenden_waehrend_der_laufzeit(tmp_path: Path) -> None:
    huelle, _ = _huelle(tmp_path, LANGSAM)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d = s.starte_messung()
        _warte_auf(lambda: d.zustand is DurchgangZustand.LAEUFT)
        d.brich_ab()
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            d.warte(timeout_s=20)
        assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN


# --- Rückruf beantwortet selbst (KB-1, Befund 03.12.): gilt als Antwort, keine Duplikate ---------


def _langsam(sitzung: Sitzung, monkeypatch: pytest.MonkeyPatch) -> None:
    """Die Steuerung verarbeitet Befehle verzögert: viele Warte-Runden vor dem Zustandswechsel."""
    steuerung = sitzung.steuerung
    original = steuerung._verarbeite

    def langsam(befehl: object) -> None:
        time.sleep(0.15)
        original(befehl)  # type: ignore[arg-type]

    monkeypatch.setattr(steuerung, "_verarbeite", langsam)


def test_threads_rueckruf_bestaetigt_pausenpunkt_selbst_ohne_entscheidung_noetig(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Umsetzen")
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()  # Standardpolitik: ANHALTEN
        aufrufe: list[str] = []

        def bestaetigen(anlass: Anlass) -> None:
            aufrufe.append(anlass.text)
            d.bestaetige()

        bericht = d.warte(bei_pausenpunkt=bestaetigen, timeout_s=20)
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig and len(bericht.messdateien) == 2
    assert aufrufe == ["Umsetzen"]  # Rückruf nur einmal, trotz vieler Warte-Runden
    assert not any("verworfen" in t for t in texte)  # kein Duplikat


def test_threads_rueckruf_bestaetigt_bei_politik_bestaetigen_ohne_duplikat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Umsetzen")
        s.messung("M2", set_datei(tmp_path))
        s.pausenpunkt("Zweiter")  # ein zweiter Punkt: ein Duplikat würde ihn überspringen
        s.messung("M3", set_datei(tmp_path))
        d = s.starte_messung(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
        bericht = d.warte(bei_pausenpunkt=lambda _a: d.bestaetige(), timeout_s=30)
        erreicht = [e.text for e in huelle._ereignisse_log if e.text.startswith("Pausenpunkt")]
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig and len(bericht.messdateien) == 3
    assert not any("verworfen" in t for t in texte)
    # beide Punkte erreicht, keiner durch ein Duplikat übergangen
    assert len(erreicht) == 2, erreicht


def test_threads_rueckruf_beantwortet_fehler_selbst_ohne_entscheidung_noetig(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()  # Standardpolitik: ANHALTEN
        aufrufe: list[str] = []

        def ueberspringen(anlass: Anlass) -> None:
            aufrufe.append(anlass.name or "")
            d.ueberspringe()

        bericht = d.warte(bei_fehler=ueberspringen, timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert aufrufe == ["M1"]
    assert dict(bericht.zusammenfassung) == {"fertig": 1, "fehler": 1, "uebersprungen": 1}
    assert not any("verworfen" in t for t in texte)


def test_threads_rueckruf_bricht_bei_fehler_selbst_ab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d: Durchgang = s.starte_messung()
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            d.warte(bei_fehler=lambda _a: d.brich_ab(), timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert not any("verworfen" in t for t in texte)


def test_threads_politik_wiederholen_und_rueckruf_wiederhole_zaehlt_eine_antwort(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d = s.starte_messung(politik=Politik(fehler=FehlerPolitik.ABBRECHEN))
        bericht = d.warte(bei_fehler=lambda _a: d.wiederhole(), timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig
    assert texte.count("Fehlerentscheidung") == 1  # nur die Antwort des Rückrufs
    assert not any("verworfen" in t for t in texte)


# --- Antwort vor dem ersten warte (KB-3, M-1): Wartereignis noch nicht abgeholt ------------------


def test_threads_antwort_vor_dem_ersten_warte_zaehlt_bei_anhalten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Umsetzen")
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()  # Standardpolitik ANHALTEN
        _warte_auf(lambda: d.offener_pausenpunkt is not None)  # ohne warte() abgeholt
        d.bestaetige()  # das Skript antwortet selbst, außerhalb von warte
        gesehen: list[SitzungsEreignis] = []
        bericht = d.warte(bei_ereignis=gesehen.append, timeout_s=30)  # kein EntscheidungNoetig
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig and len(bericht.messdateien) == 2
    assert not any("verworfen" in t for t in texte)
    # früh gezählte Ereignisse gehen trotzdem an bei_ereignis
    assert any(e.text.startswith("Pausenpunkt erreicht") for e in gesehen)


def test_threads_antwort_vor_dem_ersten_warte_zaehlt_bei_bestaetigen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Erster")
        s.messung("M2", set_datei(tmp_path))
        s.pausenpunkt("Zweiter")
        s.messung("M3", set_datei(tmp_path))
        d = s.starte_messung(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
        _warte_auf(lambda: d.offener_pausenpunkt is not None)
        d.bestaetige()  # den ersten Punkt beantwortet das Skript, den zweiten die Politik
        bericht = d.warte(timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig and len(bericht.messdateien) == 3
    assert not any("verworfen" in t for t in texte)  # keine Doppelantwort


def test_threads_antwort_vor_dem_ersten_warte_zaehlt_beim_fehler(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    _langsam(sitzung, monkeypatch)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()  # ANHALTEN
        _warte_auf(lambda: d.offener_fehler is not None)
        d.ueberspringe()
        bericht = d.warte(timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert dict(bericht.zusammenfassung) == {"fertig": 1, "fehler": 1, "uebersprungen": 1}
    assert not any("verworfen" in t for t in texte)
