"""PL-090 M9 (R-092): Probe-Anregung aus dem Skript, gegen den Simulator."""

from __future__ import annotations

from pathlib import Path

import pytest
from skript_hilfen import GIT, Fabrik, messdaten, skript_datei, sperrdatei

from ldv_automation.ablauf.steuerung import AblaufKonfiguration
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.simulator import (
    DrehbuchEreignis,
    GeneratorBleibtAn,
    SimulatorKonfiguration,
)
from ldv_automation.sitzung import Sitzung
from ldv_automation.skript import (
    ProbeFehlgeschlagen,
    ProbeGesperrt,
    SkriptFehler,
    SkriptSitzung,
    SkriptTimeout,
    an,
)
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre


def _huelle(
    tmp_path: Path,
    *,
    grenze: float | None = 2.0,
    drehbuch: tuple[DrehbuchEreignis, ...] = (),
    simulator: bool = True,
) -> tuple[SkriptSitzung, Fabrik]:
    uhr = Testuhr()
    fabrik = Fabrik(
        uhr, drehbuch=drehbuch, konfiguration=SimulatorKonfiguration(generatoren_an=False)
    )
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=grenze),
        betriebssperre=Betriebssperre(
            sperrdatei(tmp_path), ART_SKRIPT, str(skript_datei(tmp_path))
        ),
    )
    return an(
        sitzung, synchron=True, simulator=simulator, uhr=uhr, skript_pfad=skript_datei(tmp_path)
    ), fabrik


def _aus(fabrik: Fabrik) -> bool:
    modell = fabrik.erzeugt[0]._modell.werte
    return (
        modell.get("generator.signalausgabe_ein") is False
        and fabrik.erzeugt[0].anregung_phase is None
    )


def _vorbereiten(s: SkriptSitzung) -> None:
    s.setze_einstellungen(fft__linien=800)
    s.waehle_messpunkt(1)


def _generator_aufrufe(fabrik: Fabrik) -> list[str]:
    erlaubt = {"oeffne_anregungsfenster", "schreibe_generator", "schalte_signalausgabe",
               "starte_dauermessung"}  # fmt: skip
    return [n for n, _ in fabrik.erzeugt[0].aufrufe if n in erlaubt]


def test_normalpfad_with_block_stoppt_am_ende(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        assert s.probe_moeglich().moeglich
        with s.probe(1.0, amplitude_max_v=2.0) as status:
            assert status.phase == "ausgabe" and status.ok
            assert s.probe_status.phase == "ausgabe"
        assert s.probe_status.phase == "beendet" and s.probe_status.ok
    assert _aus(fabrik)


def test_ungueltige_grenze_gesperrt_ohne_geraeteaufruf(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(ProbeGesperrt) as info:
            s.probe_start(1.0, amplitude_max_v=-2.0)
        assert "Amplitudengrenze" in str(info.value)
        assert info.value.status is not None and info.value.status.phase == "gesperrt"
        with pytest.raises(ProbeGesperrt), s.probe(1.0, amplitude_max_v=-2.0):
            raise AssertionError("darf nicht betreten werden")
    assert _generator_aufrufe(fabrik) == [] and _aus(fabrik)


def test_ohne_messpunkt_oder_einstellungen_gesperrt(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        with pytest.raises(ProbeGesperrt, match="Messpunkt"):
            s.probe_start(1.0, amplitude_max_v=2.0)
        s.waehle_messpunkt(1)
        with pytest.raises(ProbeGesperrt, match="Einstellungen"):
            s.probe_start(1.0, amplitude_max_v=2.0)
    assert _generator_aufrufe(fabrik) == []


def test_grenze_ist_pflichtparameter_ohne_standardwert_s40(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(TypeError, match="amplitude_max_v"):
            s.probe_start(1.0)  # type: ignore[call-arg]
        with pytest.raises(TypeError, match="amplitude_max_v"):
            s.probe(1.0)  # type: ignore[call-arg]
        for ungueltig in (None, 0.0, float("nan"), 10.1):
            with pytest.raises(ProbeGesperrt, match="Amplitudengrenze"):
                s.probe_start(1.0, amplitude_max_v=ungueltig)  # type: ignore[arg-type]
    assert _generator_aufrufe(fabrik) == [] and _aus(fabrik)


def test_probe_laeuft_ohne_grenze_in_der_konfiguration_und_ohne_laserpruefung(
    tmp_path: Path,
) -> None:
    """S-41: Die Probe ist im Skript nutzbar; S-40: Die Eingabe allein genügt."""
    huelle, fabrik = _huelle(tmp_path, grenze=None)
    with huelle as s:
        _vorbereiten(s)
        with s.probe(1.0, amplitude_max_v=1.5) as status:
            assert status.phase == "ausgabe" and status.amplitude_max_v == 1.5
    assert _aus(fabrik)


def test_amplitude_ueber_grenze_gesperrt(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(ProbeGesperrt):
            s.probe_start(5.0, amplitude_max_v=2.0)
    assert "schalte_signalausgabe" not in _generator_aufrufe(fabrik) and _aus(fabrik)


def test_ausnahme_im_block_stoppt_und_bleibt_erhalten(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(RuntimeError, match="Skriptfehler"), s.probe(1.0, amplitude_max_v=2.0):
            raise RuntimeError("Skriptfehler")
        assert _aus(fabrik) and s.probe_status.phase == "beendet"


def test_strg_c_im_block_stoppt(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(KeyboardInterrupt), s.probe(1.0, amplitude_max_v=2.0):
            raise KeyboardInterrupt
        assert _aus(fabrik)


def test_ende_des_with_blocks_der_sitzung_stoppt_aktive_probe(tmp_path: Path) -> None:
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        s.probe_start(1.0, amplitude_max_v=2.0)
        assert s.probe_status.phase == "ausgabe"
    assert _aus(fabrik)


def test_stopp_scheitert_beim_normalende_wirft_probe_fehlgeschlagen(tmp_path: Path) -> None:
    huelle, _ = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(ProbeFehlgeschlagen), s.probe(1.0, amplitude_max_v=2.0):
            pass


def test_stopp_scheitert_bei_ausnahme_bleibt_urspruengliche_ausnahme(tmp_path: Path) -> None:
    huelle, _ = _huelle(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    with huelle as s:
        _vorbereiten(s)
        with pytest.raises(RuntimeError, match="Skriptfehler"), s.probe(1.0, amplitude_max_v=2.0):
            raise RuntimeError("Skriptfehler")


def test_durchgaenge_und_einstellungen_waehrend_der_probe_gesperrt(tmp_path: Path) -> None:
    huelle, _ = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)
        s.probe_start(1.0, amplitude_max_v=2.0)
        with pytest.raises(Exception, match="Probe-Anregung"):
            s.setze_einstellungen(fft__linien=1600)
        s.probe_stopp()
        s.setze_einstellungen(fft__linien=1600)


# --- Korrekturpaket K-M9: Abbruch beim Warten auf den Start, Aufräumen ---------------------


@pytest.mark.parametrize("abbruch", [KeyboardInterrupt(), SkriptTimeout("Zeitlimit")])
def test_abbruch_beim_warten_auf_den_start_stoppt_die_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, abbruch: BaseException
) -> None:
    """Mutante ``_stoppe_probe_still`` entfernt: der Start läuft nach, der Generator bliebe an."""
    huelle, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereiten(s)

        def abbrechen(*a: object, **k: object) -> None:
            raise abbruch

        monkeypatch.setattr(s, "_warte_bis", abbrechen)
        with pytest.raises(type(abbruch)):
            s.probe_start(1.0, amplitude_max_v=2.0)
        monkeypatch.undo()
        s.sitzung.verarbeite()  # Start und der dahinter eingereihte Stopp laufen
        assert not s.sitzung.zustandsbild().probe_aktiv
        assert _aus(fabrik)


def test_aufraeumen_im_fehlerzustand_stoppt_aktive_probe_und_gibt_sperre_frei(
    tmp_path: Path,
) -> None:
    huelle, fabrik = _huelle(tmp_path)
    sitzung = huelle.sitzung
    with pytest.raises(SkriptFehler, match="Skriptfehler"), huelle as s:
        _vorbereiten(s)
        s.probe_start(1.0, amplitude_max_v=2.0)
        assert sitzung.zustandsbild().probe_aktiv
        raise SkriptFehler("Skriptfehler")
    assert _aus(fabrik) and not sitzung.zustandsbild().probe_aktiv
    assert not sitzung._bsperre.haelt  # type: ignore[union-attr]


def test_thread_modus_abbruch_waehrend_probe_start_schaltet_ab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fabrik = Fabrik(None, konfiguration=SimulatorKonfiguration(generatoren_an=False))
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=2.0, poll_s=0.02),
        betriebssperre=Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "x.py"),
    )
    huelle = an(sitzung, besitzt_threads=True, simulator=True, skript_pfad=skript_datei(tmp_path))
    with pytest.raises(KeyboardInterrupt), huelle as s:
        _vorbereiten(s)
        echt = s._warte_bis

        def abbrechen(*a: object, **k: object) -> object:
            if k.get("was") == "Probe-Anregung starten":
                raise KeyboardInterrupt
            return echt(*a, **k)  # type: ignore[arg-type]

        monkeypatch.setattr(s, "_warte_bis", abbrechen)
        s.probe_start(1.0, amplitude_max_v=2.0)
    assert _aus(fabrik)
    assert not sitzung.zustandsbild().probe_aktiv
