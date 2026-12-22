"""A5-2 (R-081, ADR-042/043): ``messen(freigabe=...)`` der Skript-Hülle gegen den Simulator.

Der Simulator steht für die echte PSV (``an(..., simulator=False)``: die Hülle gilt als echtes
Gerät, das Gerät ist ein Simulator je Betriebsart). Es gibt keinen Testschalter im
Produktionscode. Nichts davon ist am Gerät bestätigt.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from skript_hilfen import Fabrik, messdaten, set_datei, skript_datei, sperrdatei

from ldv_automation.ablauf.freigabe import FreigabeAbgelehnt
from ldv_automation.ablauf.steuerung import DurchgangErgebnis
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.simulator import SimulatorKonfiguration, StartFehler
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import (
    STANDARD_POLITIK_MESSEN,
    DurchgangFehlgeschlagen,
    EntscheidungNoetig,
    FehlerPolitik,
    MessenGesperrt,
    PausenPolitik,
    Politik,
    SkriptFehler,
    SkriptFreigabe,
    SkriptSitzung,
    an,
)
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

SAUBER = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=False, quelle="test")
DRECKIG = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=True, quelle="test")
UNBEKANNT = BuildInfo(paket_version="0.2.0", git_hash=None, git_dirty=None, quelle="test")
FREIGABE = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft (Test)")


def _huelle(
    tmp_path: Path,
    *,
    build: BuildInfo = SAUBER,
    echt: bool = True,
    betriebsart: Betriebsart = Betriebsart.TROCKENLAUF,
    messen_start: bool = False,
    **sim: object,
) -> tuple[SkriptSitzung, Sitzung, Fabrik]:
    uhr = Testuhr()
    fabrik = Fabrik(uhr, **sim)
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=betriebsart,
        messen_start=messen_start,
        uhr=uhr,
        build_info=build,
        messdaten_wurzel=messdaten(tmp_path),
        betriebssperre=Betriebssperre(
            sperrdatei(tmp_path), ART_SKRIPT, str(skript_datei(tmp_path))
        ),
    )
    huelle = an(
        sitzung,
        synchron=True,
        simulator=not echt,
        uhr=uhr,
        skript_pfad=skript_datei(tmp_path),
    )
    return huelle, sitzung, fabrik


def _vorbereitet(s: SkriptSitzung, tmp_path: Path, *, zeitlimit_s: float | None = 60.0) -> None:
    """Eine Messung, Trockenlauf gelaufen, Messung wartet wieder (Trockenlauf bleibt gebunden)."""
    s.messung("M1", set_datei(tmp_path), zeitlimit_s=zeitlimit_s)
    s.trockenlauf()
    s.zuruecksetzen()


def _scans(fabrik: Fabrik) -> int:
    return sum(g.aufgerufene_methoden().count("starte_scan") for g in fabrik.erzeugt)


def _art(sitzung: Sitzung) -> Betriebsart:
    return sitzung.betriebsart


def _frei(sitzung: Sitzung) -> bool:
    """Die Bedingung „Skript-Freigabe liegt vor“ (nicht verbraucht, nicht erloschen)."""
    return next(v for v in sitzung.skript_voraussetzungen() if v.name == "freigabe").erfuellt


# --- Ablehnung ohne Wirkung --------------------------------------------------------------------


def test_messen_ohne_freigabe_ist_gesperrt_ohne_wirkung(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        erzeugt = len(fabrik.erzeugt)
        with pytest.raises(MessenGesperrt, match="freigabe"):
            s.messen()
        with pytest.raises(MessenGesperrt, match="freigabe"):
            s.starte_messung()
        assert sitzung.betriebsart is Betriebsart.TROCKENLAUF  # kein Betriebsartwechsel
        assert len(fabrik.erzeugt) == erzeugt  # kein neues Gerät
    assert _scans(fabrik) == 0


def test_freigabe_muss_eine_skript_freigabe_sein(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        with pytest.raises(ValueError, match="SkriptFreigabe"):
            s.messen(freigabe=True)  # type: ignore[arg-type]
        assert sitzung.betriebsart is Betriebsart.TROCKENLAUF
    assert _scans(fabrik) == 0


def test_ohne_trockenlauf_messen_mit_freigabe_moeglich(tmp_path: Path) -> None:
    """SPERR-UMB-1 (S-06): Trockenlauf ist keine Pflicht mehr; die Freigabe bleibt es."""
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        bericht = s.messen(freigabe=FREIGABE)
        assert _art(sitzung) is Betriebsart.MESSEN
        assert not _frei(sitzung)  # verbraucht
    assert bericht.vollstaendig and _scans(fabrik) == 1
    feld = bericht.lese_messprotokolle()[0]["skript_freigabe"]
    assert isinstance(feld, dict) and feld["trockenlauf_durchgang_id"] is None


@pytest.mark.parametrize("build", [DRECKIG, UNBEKANNT], ids=["git_dirty", "git_unbekannt"])
def test_unsauberer_git_stand_sperrt_messen_nicht_und_steht_im_protokoll(
    tmp_path: Path, build: BuildInfo
) -> None:
    """SPERR-UMB-1 (S-04): ``git_dirty`` True/None ist nur ein Hinweis im Messprotokoll."""
    huelle, _, fabrik = _huelle(tmp_path, build=build)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        bericht = s.messen(freigabe=FREIGABE)
    assert bericht.vollstaendig and _scans(fabrik) == 1
    protokoll = bericht.lese_messprotokolle()[0]
    assert protokoll["git_dirty"] is build.git_dirty
    assert "git_dirty" in " ".join(protokoll["einschraenkungen"])  # type: ignore[arg-type]


def test_direkter_start_in_messen_ohne_freigabe_misst_nicht(tmp_path: Path) -> None:
    """SPERR-UMB-1 (S-06): Start in MESSEN ersetzt die Freigabe nicht (Messen bleibt gesperrt)."""
    huelle, sitzung, fabrik = _huelle(tmp_path, betriebsart=Betriebsart.MESSEN, messen_start=True)
    assert sitzung.betriebsart is Betriebsart.MESSEN
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        with pytest.raises(MessenGesperrt, match="freigabe"):
            s.messen()
        with pytest.raises(MessenGesperrt):
            s.starte_messung()
        assert not _frei(sitzung)
    assert _scans(fabrik) == 0


def test_direkter_start_in_messen_mit_freigabe_misst_ohne_trockenlauf(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path, betriebsart=Betriebsart.MESSEN, messen_start=True)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        bericht = s.messen(freigabe=FREIGABE)
        assert _art(sitzung) is Betriebsart.MESSEN
    assert bericht.vollstaendig and _scans(fabrik) == 1
    assert len(fabrik.erzeugt) == 1  # kein Wechsel: von Anfang an in MESSEN


def test_direkter_start_in_messen_behaelt_die_zeitlimitpflicht(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path, betriebsart=Betriebsart.MESSEN, messen_start=True)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=None)
        with pytest.raises(MessenGesperrt, match="zeitlimit_s"):
            s.messen(freigabe=FREIGABE)
        assert not _frei(sitzung)
    assert _scans(fabrik) == 0


def test_direkter_start_in_messen_setzt_den_skriptbetrieb(tmp_path: Path) -> None:
    """``messen_start=True`` bindet an den Skriptbetrieb (Prüfauflage SPERR-UMB-1)."""
    uhr = Testuhr()
    sitzung = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        betriebsart=Betriebsart.MESSEN,
        messen_start=True,
        uhr=uhr,
        build_info=SAUBER,
        messdaten_wurzel=messdaten(tmp_path),
    )
    assert sitzung._skriptbetrieb is True


def _direkt(tmp_path: Path, **sim: Any) -> tuple[SkriptSitzung, Sitzung, Fabrik]:
    return _huelle(tmp_path, betriebsart=Betriebsart.MESSEN, messen_start=True, **sim)


@pytest.mark.parametrize(
    "konfig",
    [
        SimulatorKonfiguration(generator_aktiv=True),
        SimulatorKonfiguration(generator_aktiv=None),
        SimulatorKonfiguration(generator_aktiv=False, generatoren_an=True),
    ],
    ids=["aktiv", "unbekannt", "generatoren_an"],
)
def test_direkter_start_verweigert_den_scan_bei_aktivem_oder_unlesbarem_generator(
    tmp_path: Path, konfig: SimulatorKonfiguration
) -> None:
    """Ohne Anregung im Messweg gilt weiter: ein aktiver Generator verhindert den Scan."""
    huelle, _, fabrik = _direkt(tmp_path, konfiguration=konfig)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        with pytest.raises(DurchgangFehlgeschlagen):
            s.messen(freigabe=FREIGABE)
    assert _scans(fabrik) == 0


def test_direkter_start_verweigert_bei_nicht_gestopptem_geraet(tmp_path: Path) -> None:
    from ldv_automation.geraet.schnittstelle import GeraeteZustand

    huelle, _, fabrik = _direkt(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        fabrik.erzeugt[0].zustand = lambda: GeraeteZustand.BESCHAEFTIGT  # type: ignore[method-assign]
        with pytest.raises((FreigabeAbgelehnt, SkriptFehler)):
            s.messen(freigabe=FREIGABE)
    assert _scans(fabrik) == 0


def test_direkter_start_verweigert_ohne_unterdrueckte_meldungen(tmp_path: Path) -> None:
    huelle, _, fabrik = _direkt(
        tmp_path, konfiguration=SimulatorKonfiguration(meldungen_unterdrueckt=False)
    )
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        with pytest.raises((FreigabeAbgelehnt, SkriptFehler)):
            s.messen(freigabe=FREIGABE)
    assert _scans(fabrik) == 0


def test_direkter_start_zweiter_durchgang_braucht_neue_freigabe(tmp_path: Path) -> None:
    huelle, _, fabrik = _direkt(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        assert s.messen(freigabe=FREIGABE).vollstaendig
        s.zuruecksetzen()
        scans = _scans(fabrik)
        with pytest.raises(MessenGesperrt, match="freigabe"):
            s.messen()
        assert _scans(fabrik) == scans
        assert s.messen(freigabe=FREIGABE).vollstaendig
    assert _scans(fabrik) == scans + 1


def test_direkter_start_verweigert_bei_belegter_betriebssperre(tmp_path: Path) -> None:
    """Hält die Oberfläche die Betriebssperre, kommt das Skript nicht einmal bis zum Messen."""
    from ldv_automation.skript import GeraetBelegt
    from ldv_automation.sperre import ART_OBERFLAECHE

    fremd = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    fremd.halte()
    try:
        huelle, _, fabrik = _direkt(tmp_path)
        with pytest.raises(GeraetBelegt):
            huelle.__enter__()
        assert _scans(fabrik) == 0
    finally:
        fremd.gib_frei()


def test_oeffne_messen_nur_mit_psv(tmp_path: Path) -> None:
    from ldv_automation import skript

    with pytest.raises(ValueError, match="nur bei psv=True"):
        skript.oeffne(
            messdaten=messdaten(tmp_path),
            betriebsart=Betriebsart.MESSEN,
            sperrdatei=sperrdatei(tmp_path),
        )


def test_oeffne_psv_messen_baut_sitzung_in_messen_mit_freigabepflicht(tmp_path: Path) -> None:
    """``oeffne(psv=True, betriebsart=MESSEN)`` (Fabrik ersetzt: unter Linux keine PSV)."""
    from ldv_automation import skript

    uhr = Testuhr()
    fabrik = Fabrik(uhr)
    with mock.patch.object(skript, "erzeuge_fabrik", return_value=fabrik):
        huelle = skript.oeffne(
            messdaten=messdaten(tmp_path),
            psv=True,
            betriebsart=Betriebsart.MESSEN,
            synchron=True,
            uhr=uhr,
            skript_pfad=skript_datei(tmp_path),
            sperrdatei=sperrdatei(tmp_path),
        )
    assert huelle.sitzung.betriebsart is Betriebsart.MESSEN
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        with pytest.raises(MessenGesperrt):
            s.messen()
    assert _scans(fabrik) == 0


def test_zeitlimit_ist_pflicht_vor_jeder_wirkung(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path, zeitlimit_s=None)
        erzeugt = len(fabrik.erzeugt)
        with pytest.raises(MessenGesperrt, match=r"zeitlimit_s.*'M1'"):
            s.messen(freigabe=FREIGABE)
        assert sitzung.betriebsart is Betriebsart.TROCKENLAUF
        assert len(fabrik.erzeugt) == erzeugt
        assert not _frei(sitzung)  # keine Freigabe erteilt
    assert _scans(fabrik) == 0


# --- Erfolgsweg ---------------------------------------------------------------------------------


def test_messen_mit_freigabe_wechselt_unter_der_sperre_und_misst(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        assert _art(sitzung) is Betriebsart.TROCKENLAUF
        bericht = s.messen(freigabe=FREIGABE)
        assert _art(sitzung) is Betriebsart.MESSEN  # Wechsel über die Fassade
        assert not _frei(sitzung)  # verbraucht
    assert bericht.vollstaendig
    assert bericht.ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _scans(fabrik) == 1
    assert fabrik.erzeugt[-1].betriebsart == "messen"
    protokoll = bericht.lese_messprotokolle()[0]
    assert protokoll["quelle"] == "skript"
    feld = protokoll["skript_freigabe"]
    assert isinstance(feld, dict)
    assert feld["aufbau_geprueft"] is True
    assert feld["bemerkung"] == "Aufbau geprüft (Test)"
    assert feld["git_dirty"] is False
    assert feld["wiederholungen_max_je_messung"] == 2


def test_freigabe_gilt_nur_einen_durchgang(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        s.messen(freigabe=FREIGABE)
        s.zuruecksetzen()
        scans = _scans(fabrik)
        with pytest.raises(MessenGesperrt, match="freigabe"):
            s.messen()  # ohne neue Freigabe
        assert _scans(fabrik) == scans
        bericht = s.messen(freigabe=FREIGABE)  # neue Freigabe: erneut möglich
    assert bericht.vollstaendig


def test_simulator_probelauf_prueft_zeitlimit_ohne_freigabe_zu_verbrauchen(tmp_path: Path) -> None:
    huelle, sitzung, _ = _huelle(tmp_path, echt=False, betriebsart=Betriebsart.SIMULATOR)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        with pytest.raises(MessenGesperrt, match="zeitlimit_s"):
            s.messen(freigabe=FREIGABE)
        s.setze_zeitlimit("M1", 60.0)
        bericht = s.messen(freigabe=FREIGABE)
        assert sitzung.betriebsart is Betriebsart.SIMULATOR
    assert bericht.vollstaendig
    assert "skript_freigabe" not in bericht.lese_messprotokolle()[0]


def test_simulator_ohne_freigabe_bleibt_wie_bisher(tmp_path: Path) -> None:
    huelle, _, _ = _huelle(tmp_path, echt=False, betriebsart=Betriebsart.SIMULATOR)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        assert s.messen().vollstaendig  # Standardpolitik ANHALTEN, kein Zeitlimit nötig


# --- Zeitlimit je Messung in der Steuerung (auch nachträglich geändert) -------------------------


def test_nachtraeglich_geaenderte_messung_ohne_zeitlimit_wird_verweigert(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        m2 = s.messung("M2", set_datei(tmp_path), zeitlimit_s=60.0)
        s.trockenlauf()
        s.zuruecksetzen()
        d = s.starte_messung(freigabe=FREIGABE)
        s.setze_zeitlimit(m2, None)  # nach der Prüfung der Hülle geändert
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            d.warte()
    assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _scans(fabrik) == 1  # nur M1; M2 erreicht ScanEx nie
    protokolle = fehler.value.bericht.lese_messprotokolle()
    assert [p["status"] for p in protokolle] == ["fertig", "fehler"]
    fehlerfeld = protokolle[1]["fehler"]
    assert isinstance(fehlerfeld, dict)
    assert fehlerfeld["art"] == "verweigert"
    assert "zeitlimit_s" in str(fehlerfeld["text"])


# --- Politik ------------------------------------------------------------------------------------


def test_standardpolitik_der_messung_bricht_bei_fehler_ab(tmp_path: Path) -> None:
    assert STANDARD_POLITIK_MESSEN.fehler is FehlerPolitik.ABBRECHEN
    assert STANDARD_POLITIK_MESSEN.pausenpunkt is PausenPolitik.ANHALTEN
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _vorbereitet(s, tmp_path)
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.messen(freigabe=FREIGABE)  # keine Politik angegeben: nicht stehen bleiben
    assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _scans(fabrik) == 1  # keine Wiederholung


def test_wiederholgrenze_zwei_je_messung_dann_abbruch(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(
        tmp_path,
        drehbuch=(StartFehler(vorgang=0), StartFehler(vorgang=1), StartFehler(vorgang=2)),
    )
    with huelle as s:
        _vorbereitet(s, tmp_path)
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.messen(
                freigabe=FREIGABE,
                politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2),
            )
    assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _scans(fabrik) == 3  # erster Versuch + 2 Wiederholungen, nie mehr


def test_pausenpunkt_standard_haelt_an_und_skript_waehlt(tmp_path: Path) -> None:
    huelle, _, _ = _huelle(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        s.pausenpunkt("Sensor umsetzen")
        s.messung("M2", set_datei(tmp_path), zeitlimit_s=60.0)
        s.trockenlauf(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
        s.zuruecksetzen()
        d = s.starte_messung(freigabe=FREIGABE)
        with pytest.raises(EntscheidungNoetig) as stopp:  # Standard ANHALTEN
            d.warte()
        assert stopp.value.info.art == "pausenpunkt"
        d.bestaetige()  # das Skript wählt
        bericht = d.warte()
    assert bericht.vollstaendig


# --- Verworfener Start: die Freigabe ist verbraucht, das Skript erfährt es -----------------------


def test_im_geraete_thread_verworfener_start_meldet_verbrauchte_freigabe(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        ereignisse: list[str] = []
        d = s.starte_messung(freigabe=FREIGABE)
        # Zweitprüfung im Geräte-Thread: die Messdaten-Wurzel wird dort als ungeeignet erkannt
        with (
            mock.patch(
                "ldv_automation.ablauf.steuerung.pruefe_messdaten_ordner",
                return_value=("Test: Wurzel ungeeignet",),
            ),
            pytest.raises(SkriptFehler, match=r"Start verworfen.*Skript-Freigabe ist verbraucht"),
        ):
            d.warte(bei_ereignis=lambda e: ereignisse.append(f"{e.art}: {e.text}"))
        assert not _frei(sitzung)  # verbraucht
        assert any("befehl_verworfen" in e and "Wurzel ungeeignet" in e for e in ereignisse)
    assert _scans(fabrik) == 0


def test_fehler_der_wurzelpruefung_verwirft_den_start_ohne_scan(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _vorbereitet(s, tmp_path)
        d = s.starte_messung(freigabe=FREIGABE)
        with (
            mock.patch(
                "ldv_automation.ablauf.steuerung.pruefe_messdaten_ordner",
                side_effect=PermissionError("verboten"),
            ),
            pytest.raises(SkriptFehler, match=r"Start verworfen.*Skript-Freigabe ist verbraucht"),
        ):
            d.warte()
        assert not _frei(sitzung)
    assert _scans(fabrik) == 0


@pytest.mark.parametrize("echt", [True, False], ids=["echtes_geraet", "simulator_probelauf"])
def test_wiederholen_gilt_nur_fuer_ueberspringbare_arten(tmp_path: Path, echt: bool) -> None:
    """Ein Vorprüfungsfehler wird mit Freigabe nie wiederholt (auch nicht im Probelauf)."""
    art = Betriebsart.TROCKENLAUF if echt else Betriebsart.SIMULATOR
    huelle, _, fabrik = _huelle(tmp_path, echt=echt, betriebsart=art)
    with huelle as s:
        if echt:
            _vorbereitet(s, tmp_path)
        else:
            s.messung("M1", set_datei(tmp_path), zeitlimit_s=60.0)
        s.messung("M2", tmp_path / "gibt_es_nicht.set", zeitlimit_s=60.0)
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.messen(
                freigabe=FREIGABE,
                politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2),
            )
    protokolle = fehler.value.bericht.lese_messprotokolle()
    assert [(p["name"], p["versuch"], p["status"]) for p in protokolle] == [
        ("M1", 1, "fertig"),
        ("M2", 1, "fehler"),  # kein zweiter Versuch
    ]
    assert _scans(fabrik) == 1
