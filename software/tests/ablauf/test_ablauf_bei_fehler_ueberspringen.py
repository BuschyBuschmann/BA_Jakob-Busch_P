"""R-019 (O1/N6): Haken „bei Fehler überspringen“ in der Ablaufsteuerung (A1-A3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung

from ldv_automation.ablauf.abgleich import AbgleichModus, AbgleichRegel
from ldv_automation.ablauf.fehlerstrategie import (
    IMMER_ANHALTEN,
    FehlerArt,
    FehlerEreignis,
    FehlerReaktion,
    UeberspringenBeiFehler,
)
from ldv_automation.ablauf.steuerung import (
    AblaufKonfiguration,
    DurchgangZustand,
    Fehlerentscheidung,
)
from ldv_automation.domaene.eintraege import MessungZustand
from ldv_automation.geraet.schnittstelle import Abgleich3D, AbgleichStand
from ldv_automation.geraet.simulator import (
    Haenger,
    SimulatorKonfiguration,
    StartFehler,
    TeilLaden,
)


def _zustaende(a: Aufbau) -> list[str]:
    return [e.zustand.value for e in a.ws.eintraege()]


def _zwei(tmp_path: Path, **kw: object) -> Aufbau:
    return aufbau(
        tmp_path,
        [messung(tmp_path, "M1", zeitlimit_s=5.0), messung(tmp_path, "M2")],
        **kw,  # type: ignore[arg-type]
    )


def test_a1_ohne_haken_keine_weitere_messung_und_entscheidung_bleibt_moeglich(
    tmp_path: Path,
) -> None:
    a = _zwei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _zustaende(a) == ["fehler", "wartend"]
    assert "aus" in str(a.protokoll("2026-11-02_Messergebnis")["fehlerstrategie"])
    assert a.protokoll("2026-11-02_Messergebnis")["fehlerentscheidung"] == "ausstehend"
    a.steuerung.entscheide(Fehlerentscheidung.UEBERSPRINGEN)
    a.steuerung.bis_ruhe()
    assert _zustaende(a) == ["fehler", "fertig"]


@pytest.mark.parametrize(
    "entscheidung", [Fehlerentscheidung.WIEDERHOLEN, Fehlerentscheidung.ABBRECHEN]
)
def test_a1_wiederholen_und_abbrechen_bleiben_moeglich(
    tmp_path: Path, entscheidung: Fehlerentscheidung
) -> None:
    a = _zwei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte()
    a.steuerung.bis_ruhe()
    a.steuerung.entscheide(entscheidung)
    a.steuerung.bis_ruhe()
    if entscheidung is Fehlerentscheidung.WIEDERHOLEN:
        # Entscheidung angenommen: M1 läuft erneut (der Simulator wirft denselben Fehler nochmals).
        assert [e.daten["entscheidung"] for e in a.ereignisse if e.art == "fehlerentscheidung"] == [
            "wiederholen"
        ]
        assert _zustaende(a)[1] == "wartend"
    else:
        assert _zustaende(a)[1] == "wartend"
        assert a.steuerung.zustand is DurchgangZustand.BEENDET


def test_a2_mit_haken_wird_uebersprungen_und_naechste_startet(tmp_path: Path) -> None:
    a = _zwei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.BEENDET
    assert _zustaende(a) == ["fehler", "fertig"]
    p = a.protokoll("2026-11-02_Messergebnis")
    assert p["fehlerentscheidung"] == "ueberspringen"
    assert "überspringen: an" in str(p["fehlerstrategie"])
    assert a.steuerung.momentaufnahme().laufinfo[a.ws.eintraege()[0].id].uebersprungen
    arten = [e.art for e in a.ereignisse]
    assert "uebersprungen_nach_fehler" in arten
    fehler = next(e for e in a.ereignisse if e.art == "fehler")
    assert fehler.daten["reaktion"] == "ueberspringen"  # Vorbereitung R-025: Art folgt aus Reaktion
    start = next(e for e in a.ereignisse if e.art == "durchgang_start")
    assert start.daten["bei_fehler_ueberspringen"] is True
    # Folgemessung zeigt dieselbe Einstellung im Protokoll
    assert "überspringen: an" in str(a.protokoll("2026-11-02_Messergebnis_2")["fehlerstrategie"])


def test_a2_zeitlimit_mit_haken_wird_uebersprungen(tmp_path: Path) -> None:
    a = _zwei(tmp_path, drehbuch=[Haenger(vorgang=0)])
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert _zustaende(a) == ["fehler", "fertig"]
    fehler = a.protokoll("2026-11-02_Messergebnis")["fehler"]
    assert isinstance(fehler, dict) and fehler["art"] == "zeitlimit"


def test_a3_geraet_unklar_haelt_mit_haken_immer_an(tmp_path: Path) -> None:
    a = _zwei(tmp_path, drehbuch=[Haenger(vorgang=0, stop_wirkt=False)])
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert _zustaende(a) == ["fehler", "wartend"]
    assert "uebersprungen_nach_fehler" not in [e.art for e in a.ereignisse]
    assert "starte_scan" not in a.sim.aufgerufene_methoden()[-3:]


def test_a3_abweichung_haelt_mit_haken_an(tmp_path: Path) -> None:
    a = _zwei(tmp_path, drehbuch=[TeilLaden(vorgang=0)])
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _zustaende(a) == ["fehler", "wartend"]


def test_a3_fremde_aktivitaet_haelt_mit_haken_an(tmp_path: Path) -> None:
    a = _zwei(tmp_path, sim_konfiguration=SimulatorKonfiguration(fremde_messung=True))
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _zustaende(a) == ["fehler", "wartend"]


@pytest.mark.parametrize("art", [x for x in FehlerArt if x in IMMER_ANHALTEN])
def test_a3_strategie_ueberspringt_nie_sicherheitsarten(tmp_path: Path, art: FehlerArt) -> None:
    e = FehlerEreignis(art=art, text="x", messung=messung(tmp_path, "M"), gestartet=False)
    assert UeberspringenBeiFehler().entscheide(e) is FehlerReaktion.ANHALTEN_UND_FRAGEN


def test_a3_steuerung_stuft_fremde_strategie_fuer_sicherheitsarten_herab(tmp_path: Path) -> None:
    class Immer:
        bezeichnung = "Immer (Test)"

        def entscheide(self, ereignis: FehlerEreignis) -> FehlerReaktion:
            return FehlerReaktion.UEBERSPRINGEN

    a = _zwei(
        tmp_path,
        strategie=Immer(),
        sim_konfiguration=SimulatorKonfiguration(fremde_messung=True),
    )
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert a.ws.eintraege()[0].zustand is MessungZustand.FEHLER


def test_a3_mengen_sind_festgelegt() -> None:
    """Neue Fehlerart ⇒ Test rot: Es muss bewusst entschieden werden, ob sie überspringbar ist."""
    assert {
        FehlerArt.GERAET_UNKLAR,
        FehlerArt.GERAET_NICHT_BEREIT,
        FehlerArt.VERWEIGERT,
        FehlerArt.ABWEICHUNG,
        FehlerArt.ABGLEICH,
    } == IMMER_ANHALTEN
    ueberspringbar = frozenset(FehlerArt) - IMMER_ANHALTEN
    assert ueberspringbar == {
        FehlerArt.VORPRUEFUNG,
        FehlerArt.GERAET,
        FehlerArt.ZEITLIMIT,
        FehlerArt.KEINE_DATEI,
    }


def test_a3_verweigerte_freigabe_haelt_mit_haken_an(tmp_path: Path) -> None:
    a = _zwei(tmp_path)
    a.starte(freigabe=False, bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _zustaende(a) == ["fehler", "wartend"]
    fehler = a.protokoll("2026-11-02_Messergebnis")["fehler"]
    assert isinstance(fehler, dict) and fehler["art"] == "verweigert"


def test_a3_abgleich_verweigert_haelt_mit_haken_an(tmp_path: Path) -> None:
    schlecht = AbgleichStand(
        abgleich_3d=(Abgleich3D(index=0, gueltig=False, qualitaet_ist_m=0.5),), anzahl_3d=1
    )
    a = _zwei(
        tmp_path,
        sim_konfiguration=SimulatorKonfiguration(abgleich=schlecht),
        konfiguration=AblaufKonfiguration(abgleich=AbgleichRegel(modus=AbgleichModus.VERWEIGERN)),
    )
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _zustaende(a) == ["fehler", "wartend"]
    fehler = a.protokoll("2026-11-02_Messergebnis")["fehler"]
    assert isinstance(fehler, dict) and fehler["art"] == "abgleich"


def test_zustandsbild_flag_folgt_dem_start(tmp_path: Path) -> None:
    a = _zwei(tmp_path)
    assert not a.steuerung.momentaufnahme().bei_fehler_ueberspringen
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().bei_fehler_ueberspringen
