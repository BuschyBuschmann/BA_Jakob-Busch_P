"""Abgleich der Frequenzachse (R-024, Paket A8-1): Vergleich und Verdrahtung im Ablauf.

Referenzfall: Beispieldatei ``Input/20261012_ref_Mitte.svd`` mit 1600 Linien, Bandbreite
1000 Hz, Δf = 1000/1600 = 0,625 Hz = 2500/4000 (fs/N). Die Ablauftests benutzen einen Fake-Leser
und die Zahlen des Simulatorstands (800 Linien, 3125 Hz, Δf = 3,90625 Hz); keine Gerätewerte.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung

from ldv_automation.ablauf.achsenabgleich import (
    ACHSE_RTOL_STANDARD,
    STATUS_ABWEICHUNG,
    STATUS_GEPRUEFT,
    STATUS_NICHT_PRUEFBAR,
    VERMERK_GEPRUEFT,
    DateiAchse,
    nicht_pruefbar,
    pruefe_toleranz,
    vergleiche_achse,
)
from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangErgebnis
from ldv_automation.geraet.simulator import DrehbuchEreignis, KeineDatei, ScanFehler
from ldv_automation.protokoll.messprotokoll import frequenzachse_zu_dict

BASIS = "2026-11-02_Messergebnis"


def _soll(linien: object = 1600, df: object = 0.625, psv: object = 0.625) -> dict[str, object]:
    return {
        "linien_anzahl": linien,
        "delta_f_berechnet_hz": df,
        "delta_f_psv_hz": psv,
        "nicht_lesbar": {},
    }


IST = DateiAchse(linien=1600, delta_f_hz=0.625, bandbreite_hz=1000.0)


# --- Vergleich (Referenzfälle) ------------------------------------------------------------


def test_referenz_selbstkonsistenz_beispieldatei() -> None:
    assert 1000.0 / 1600 == 2500.0 / 4000 == 0.625  # exakt darstellbar


def test_uebereinstimmung_ist_geprueft() -> None:
    e = vergleiche_achse(_soll(), IST, 1e-6)
    assert e.status == STATUS_GEPRUEFT
    assert e.vermerk == VERMERK_GEPRUEFT == "Achse geprüft"
    assert e.abweichung_rel == 0.0
    assert e.soll == {
        "linien": 1600,
        "delta_f_hz": 0.625,
        "quelle": "delta_f_berechnet_hz (Bandbreite/Linien)",
        "delta_f_psv_hz": 0.625,
    }
    assert e.ist == {"linien": 1600, "delta_f_hz": 0.625, "bandbreite_hz": 1000.0}


def test_linienzahl_abweichend_ist_abweichung_auch_bei_gleichem_delta_f() -> None:
    e = vergleiche_achse(_soll(linien=800), IST, 1e-6)
    assert e.status == STATUS_ABWEICHUNG
    assert "Linienzahl Soll 800, Datei 1600" in e.vermerk
    assert "Δf" not in e.vermerk  # Δf stimmt, nur die Linienzahl weicht ab


@pytest.mark.parametrize(
    ("faktor", "erwartet"),
    [(1 + 5e-7, STATUS_GEPRUEFT), (1 + 2e-6, STATUS_ABWEICHUNG), (1 - 2e-6, STATUS_ABWEICHUNG)],
)
def test_delta_f_toleranz_relativ_1e6(faktor: float, erwartet: str) -> None:
    ist = DateiAchse(linien=1600, delta_f_hz=0.625 * faktor, bandbreite_hz=1000.0)
    e = vergleiche_achse(_soll(), ist, 1e-6)
    assert e.status == erwartet
    assert e.abweichung_rel == pytest.approx(abs(faktor - 1), rel=1e-6)


def test_toleranz_ist_konfigurierbar() -> None:
    ist = DateiAchse(linien=1600, delta_f_hz=0.625 * (1 + 2e-6), bandbreite_hz=1000.0)
    assert vergleiche_achse(_soll(), ist, 1e-5).status == STATUS_GEPRUEFT
    assert vergleiche_achse(_soll(), ist, 1e-6).status == STATUS_ABWEICHUNG
    assert vergleiche_achse(_soll(), ist, 1e-6).toleranz_rel == 1e-6


def test_soll_delta_f_ist_der_berechnete_wert_nicht_der_psv_wert() -> None:
    """``delta_f_psv_hz`` (Einheit unbestätigt) wird protokolliert, aber nie beurteilt."""
    e = vergleiche_achse(_soll(psv=999.0), IST, 1e-6)
    assert e.status == STATUS_GEPRUEFT
    assert e.soll is not None and e.soll["delta_f_psv_hz"] == 999.0
    # Ohne berechneten Wert gibt es keinen Rückgriff auf den PSV-Wert.
    e2 = vergleiche_achse(_soll(df=None, psv=0.625), IST, 1e-6)
    assert e2.status == STATUS_NICHT_PRUEFBAR


def test_bandbreite_der_datei_wird_nicht_beurteilt() -> None:
    ist = DateiAchse(linien=1600, delta_f_hz=0.625, bandbreite_hz=123.0)
    assert vergleiche_achse(_soll(), ist, 1e-6).status == STATUS_GEPRUEFT


@pytest.mark.parametrize("schlecht", [None, math.nan, math.inf, 0.0, -1.0, True])
def test_soll_delta_f_unbrauchbar_ist_nicht_pruefbar(schlecht: object) -> None:
    e = vergleiche_achse(_soll(df=schlecht), IST, 1e-6)
    assert e.status == STATUS_NICHT_PRUEFBAR
    assert "delta_f_berechnet_hz" in e.vermerk
    assert e.abweichung_rel is None and e.ist is None


@pytest.mark.parametrize("schlecht", [None, 0, -5, True, 1600.5, "1600"])
def test_soll_linien_unbrauchbar_ist_nicht_pruefbar(schlecht: object) -> None:
    e = vergleiche_achse(_soll(linien=schlecht), IST, 1e-6)
    assert e.status == STATUS_NICHT_PRUEFBAR
    assert "linien_anzahl" in e.vermerk


def test_nicht_lesbar_grund_aus_frequenzachse_steht_im_vermerk() -> None:
    soll = frequenzachse_zu_dict(None)  # Einstellungsstand nicht gelesen
    e = vergleiche_achse(soll, IST, 1e-6)
    assert e.status == STATUS_NICHT_PRUEFBAR
    assert "Einstellungsstand nicht gelesen" in e.vermerk


@pytest.mark.parametrize(
    "ist",
    [
        DateiAchse(linien=0, delta_f_hz=0.625, bandbreite_hz=1.0),
        DateiAchse(linien=1600, delta_f_hz=math.nan, bandbreite_hz=1.0),
        DateiAchse(linien=1600, delta_f_hz=0.0, bandbreite_hz=1.0),
    ],
)
def test_ist_unbrauchbar_ist_nicht_pruefbar(ist: DateiAchse) -> None:
    assert vergleiche_achse(_soll(), ist, 1e-6).status == STATUS_NICHT_PRUEFBAR


def test_ergebnis_dict_ist_streng_json_sicher() -> None:
    e = vergleiche_achse(_soll(), IST, 1e-6)
    json.dumps(e.als_dict(), allow_nan=False)
    n = nicht_pruefbar("Grund", 1e-6, _soll(df=math.nan))
    json.dumps(n.als_dict(), allow_nan=False)
    assert n.soll is not None and n.soll["delta_f_hz"] is None


@pytest.mark.parametrize("rtol", [-1e-6, math.nan, math.inf, True, "1e-6"])
def test_ungueltige_toleranz_wird_abgelehnt(rtol: object) -> None:
    with pytest.raises(ValueError, match="achse_rtol"):
        pruefe_toleranz(rtol)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="achse_rtol"):
        AblaufKonfiguration(achse_rtol=rtol)  # type: ignore[arg-type]


def test_standardtoleranz_ist_1e6() -> None:
    assert ACHSE_RTOL_STANDARD == 1e-6
    assert AblaufKonfiguration().achse_rtol == 1e-6


# --- Verdrahtung im Ablauf (Simulator, Fake-Leser) ----------------------------------------


def _leser(
    linien: int = 800, df: float = 3125.0 / 800, aufrufe: list[Path] | None = None
) -> Callable[[Path], DateiAchse]:
    def leser(pfad: Path) -> DateiAchse:
        if aufrufe is not None:
            aufrufe.append(pfad)
        return DateiAchse(linien=linien, delta_f_hz=df, bandbreite_hz=3125.0)

    return leser


def _lauf(
    tmp_path: Path,
    leser: Callable[[Path], DateiAchse] | None,
    *,
    drehbuch: Sequence[DrehbuchEreignis] = (),
    konfiguration: AblaufKonfiguration | None = None,
) -> Aufbau:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1")],
        achsenleser=leser,
        drehbuch=drehbuch,
        konfiguration=konfiguration,
    )
    a.starte()
    a.steuerung.bis_ruhe()
    return a


def _arten(a: Aufbau) -> list[str]:
    return [e.art for e in a.ereignisse]


def test_ablauf_uebereinstimmung_vermerk_und_ereignis(tmp_path: Path) -> None:
    aufrufe: list[Path] = []
    a = _lauf(tmp_path, _leser(aufrufe=aufrufe))
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    feld = a.protokoll(BASIS)["achsenabgleich"]
    assert isinstance(feld, dict)
    assert feld["status"] == STATUS_GEPRUEFT and feld["vermerk"] == "Achse geprüft"
    assert feld["soll"]["linien"] == 800 and feld["ist"]["linien"] == 800
    assert feld["toleranz_rel"] == 1e-6
    assert [e.text for e in a.ereignisse if e.art == "achse_geprueft"] == [
        "Messung 'M1': Achse geprüft"
    ]
    assert aufrufe == [a.ordner() / f"{BASIS}.svd"]
    assert a.protokoll(BASIS)["status"] == "fertig"
    assert a.protokoll(BASIS)["schema_version"] == 4


def test_ablauf_abweichung_warnt_und_laeuft_weiter(tmp_path: Path) -> None:
    a = _lauf(tmp_path, _leser(linien=1600))
    stand = a.steuerung.momentaufnahme()
    assert stand.ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    p = a.protokoll(BASIS)
    assert p["status"] == "fertig" and p["fehler"] is None
    assert p["achsenabgleich"]["status"] == STATUS_ABWEICHUNG  # type: ignore[index]
    warn = [e for e in a.ereignisse if e.art == "achse_warnung"]
    assert len(warn) == 1 and "Linienzahl Soll 800, Datei 1600" in warn[0].text
    assert "achse_geprueft" not in _arten(a)
    assert "fehler" not in _arten(a)


def test_ablauf_delta_f_abweichung_warnt(tmp_path: Path) -> None:
    a = _lauf(tmp_path, _leser(df=3125.0 / 800 * (1 + 2e-6)))
    assert a.protokoll(BASIS)["achsenabgleich"]["status"] == STATUS_ABWEICHUNG  # type: ignore[index]
    assert "achse_warnung" in _arten(a)


def test_ablauf_toleranz_aus_konfiguration(tmp_path: Path) -> None:
    a = _lauf(
        tmp_path,
        _leser(df=3125.0 / 800 * (1 + 2e-6)),
        konfiguration=AblaufKonfiguration(achse_rtol=1e-5),
    )
    feld = a.protokoll(BASIS)["achsenabgleich"]
    assert feld["status"] == STATUS_GEPRUEFT and feld["toleranz_rel"] == 1e-5  # type: ignore[index]


def test_ablauf_leser_wirft_ist_nicht_pruefbar_und_ablauf_laeuft(tmp_path: Path) -> None:
    def kaputt(pfad: Path) -> DateiAchse:
        raise RuntimeError("Datei gesperrt")

    a = _lauf(tmp_path, kaputt)
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    p = a.protokoll(BASIS)
    assert p["status"] == "fertig"
    feld = p["achsenabgleich"]
    assert feld["status"] == STATUS_NICHT_PRUEFBAR  # type: ignore[index]
    assert "RuntimeError: Datei gesperrt" in feld["vermerk"]  # type: ignore[index]
    assert [e.art for e in a.ereignisse if e.art.startswith("achse_")] == ["achse_hinweis"]


def test_ablauf_zwei_messungen_je_scan_ein_abgleich(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1"), messung(tmp_path, "M2")], achsenleser=_leser())
    a.starte()
    a.steuerung.bis_ruhe()
    assert _arten(a).count("achse_geprueft") == 2


def test_ablauf_trockenlauf_ohne_feld_und_ohne_leseraufruf(tmp_path: Path) -> None:
    aufrufe: list[Path] = []
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1")],
        betriebsart="trockenlauf",
        achsenleser=_leser(aufrufe=aufrufe),
    )
    a.starte(trockenlauf=True, freigabe=False)
    a.steuerung.bis_ruhe()
    assert "achsenabgleich" not in a.protokoll(BASIS)
    assert aufrufe == []
    assert not [e for e in a.ereignisse if e.art.startswith("achse_")]


def test_ablauf_fehler_im_scan_ohne_feld(tmp_path: Path) -> None:
    aufrufe: list[Path] = []
    a = _lauf(
        tmp_path,
        _leser(aufrufe=aufrufe),
        drehbuch=[ScanFehler(vorgang=0, nach_s=0.0)],
    )
    p = a.protokoll(BASIS)
    assert p["status"] == "fehler"
    assert "achsenabgleich" not in p
    assert aufrufe == []


def test_ablauf_ohne_datei_ohne_feld(tmp_path: Path) -> None:
    aufrufe: list[Path] = []
    a = _lauf(tmp_path, _leser(aufrufe=aufrufe), drehbuch=[KeineDatei(vorgang=0)])
    assert "achsenabgleich" not in a.protokoll(BASIS)
    assert aufrufe == []


def test_ablauf_ohne_leser_unveraendert(tmp_path: Path) -> None:
    a = _lauf(tmp_path, None)
    assert "achsenabgleich" not in a.protokoll(BASIS)
    assert not [e for e in a.ereignisse if e.art.startswith("achse_")]
    assert a.protokoll(BASIS)["status"] == "fertig"


def test_protokolle_mit_und_ohne_feld_sind_lesbar(tmp_path: Path) -> None:
    from ldv_automation.protokoll.messprotokoll import lese_messprotokoll

    (tmp_path / "ohne").mkdir()
    (tmp_path / "mit").mkdir()
    ohne = _lauf(tmp_path / "ohne", None)
    mit = _lauf(tmp_path / "mit", _leser())
    assert "achsenabgleich" not in lese_messprotokoll(ohne.ordner() / f"{BASIS}.protokoll.json")
    gelesen = lese_messprotokoll(mit.ordner() / f"{BASIS}.protokoll.json")
    assert gelesen["achsenabgleich"]["status"] == STATUS_GEPRUEFT  # type: ignore[index]


def test_simulatordatei_ist_mit_dem_echten_leser_nicht_pruefbar(tmp_path: Path) -> None:
    """Der Simulator schreibt keine .svd: Vermerk „nicht prüfbar“, Messung bleibt fertig."""
    from ldv_automation.zusammenbau import erzeuge_achsenleser

    a = _lauf(tmp_path, erzeuge_achsenleser())
    p = a.protokoll(BASIS)
    assert p["status"] == "fertig"
    feld = p["achsenabgleich"]
    assert feld["status"] == STATUS_NICHT_PRUEFBAR  # type: ignore[index]
    assert "Messdatei nicht lesbar" in feld["vermerk"]  # type: ignore[index]
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG


def test_nicht_endliche_relative_abweichung_ist_nicht_pruefbar_und_json_faehig() -> None:
    """Soll 1e-300, Ist 1e300: |Δ|/Soll läuft zu Inf über (nicht JSON-fähig)."""
    ist = DateiAchse(linien=1600, delta_f_hz=1e300, bandbreite_hz=1000.0)
    e = vergleiche_achse(_soll(df=1e-300), ist, 1e-6)
    assert e.status == STATUS_NICHT_PRUEFBAR
    assert "nicht endlich" in e.vermerk
    assert e.abweichung_rel is None and e.ist is None
    json.dumps(e.als_dict(), allow_nan=False)
