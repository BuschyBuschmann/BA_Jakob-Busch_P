"""Warnung bei mehreren PSV-Prozessen vor dem Start, PIDs im Messprotokoll (R-002, B3a)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ldv_automation.ablauf.steuerung import DurchgangErgebnis
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.eintraege import Messung
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Simulator
from ldv_automation.protokoll.messprotokoll import (
    OPTIONALE_FELDER,
    SCHEMA_VERSION,
    lese_messprotokoll,
)
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.psv_prozesse import (
    ProzessEintrag,
    ProzessLeser,
    ProzessListeFehler,
    ProzessStand,
    pruefe_psv_prozesse,
)
from ldv_automation.sitzung import Betriebsart, Sitzung

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")
ZWEI: list[ProzessEintrag] = [("PSV.exe", 8932), ("explorer.exe", 4), ("PSV.exe", 9992)]
EIN: list[ProzessEintrag] = [("PSV.exe", 9992), ("explorer.exe", 4)]


class Zaehler:
    """Attrappe der Prozessliste, zählt die Abfragen."""

    def __init__(self, eintraege: list[ProzessEintrag] | Exception) -> None:
        self.eintraege = eintraege
        self.aufrufe = 0

    def __call__(self) -> list[ProzessEintrag]:
        self.aufrufe += 1
        if isinstance(self.eintraege, Exception):
            raise self.eintraege
        return self.eintraege


def _sitzung(
    tmp_path: Path,
    leser: ProzessLeser | None,
    *,
    pflicht: bool = True,
    name: str = "PSV.exe",
) -> Sitzung:
    uhr = Testuhr()
    tmp_path.mkdir(parents=True, exist_ok=True)
    wurzel = tmp_path / "daten"
    wurzel.mkdir(exist_ok=True)
    set_datei = tmp_path / "basis.set"
    set_datei.write_bytes(b"SET")

    def fabrik(art: Betriebsart) -> Messgeraet:
        return Simulator(uhr.monotonic, betriebsart=art.value)

    s = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        sperre_pflicht=lambda _art: pflicht,
        psv_prozess_leser=leser,
        psv_prozessname=name,
    )
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=str(set_datei)))
    return s


def _protokoll(s: Sitzung) -> dict[str, object]:
    ordner = Path(s.zustandsbild().durchgangsordner or "")
    return json.loads(next(ordner.glob("*.protokoll.json")).read_text("utf-8"))  # type: ignore[no-any-return]


def test_zwei_prozesse_warnung_vor_dem_start_und_beide_pids_im_protokoll(tmp_path: Path) -> None:
    """R-002: Warnung vor dem Start, beide PIDs im Protokoll; der Start ist nicht blockiert."""
    s = _sitzung(tmp_path, Zaehler(ZWEI))
    stand = s.pruefe_psv_prozesse()  # Vorprüfung (Start-/Prüfdialog)
    assert stand is not None and stand.pids == (8932, 9992)
    s.hole_ereignisse()
    s.starte("d")
    ereignisse = [e for e in s.hole_ereignisse() if e.art == "psv_prozesse_warnung"]
    assert len(ereignisse) == 1
    assert "2 PSV-Prozesse (PIDs 8932, 9992)" in ereignisse[0].text
    bild_ereignis = ereignisse[0].bild
    assert bild_ereignis is not None and bild_ereignis.psv_prozess_warnung == ereignisse[0].text
    s.verarbeite()
    bild = s.zustandsbild()
    assert bild.ergebnis is DurchgangErgebnis.VOLLSTAENDIG  # Messung läuft trotz Warnung
    assert bild.psv_prozess_warnung == ereignisse[0].text
    feld = _protokoll(s)["psv_prozesse"]
    assert feld == {"prozessname": "PSV.exe", "pids": [8932, 9992], "lesbar": True, "grund": None}


def test_ein_prozess_keine_warnung_pid_trotzdem_im_protokoll(tmp_path: Path) -> None:
    s = _sitzung(tmp_path, Zaehler(EIN))
    s.hole_ereignisse()
    s.starte("d")
    s.verarbeite()
    assert not [e for e in s.hole_ereignisse() if e.art == "psv_prozesse_warnung"]
    assert s.zustandsbild().psv_prozess_warnung is None
    assert _protokoll(s)["psv_prozesse"] == {
        "prozessname": "PSV.exe",
        "pids": [9992],
        "lesbar": True,
        "grund": None,
    }


def test_kein_prozess_milder_hinweis_start_bleibt_moeglich(tmp_path: Path) -> None:
    s = _sitzung(tmp_path, Zaehler([("explorer.exe", 4)]))
    s.hole_ereignisse()
    s.starte("d")
    s.verarbeite()
    assert [e.art for e in s.hole_ereignisse() if e.art == "psv_prozesse_warnung"]
    warnung = s.zustandsbild().psv_prozess_warnung
    assert warnung is not None and "Kein Prozess „PSV.exe“ gefunden" in warnung
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _protokoll(s)["psv_prozesse"]["pids"] == []  # type: ignore[index]


def test_prozessliste_nicht_lesbar_hinweis_kein_absturz_start_bleibt_moeglich(
    tmp_path: Path,
) -> None:
    s = _sitzung(tmp_path, Zaehler(ProzessListeFehler("Prozessliste nur unter Windows lesbar")))
    s.hole_ereignisse()
    s.starte("d")
    ereignisse = [e for e in s.hole_ereignisse() if e.art == "psv_prozesse_warnung"]
    assert len(ereignisse) == 1 and "nicht lesbar" in ereignisse[0].text
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    feld = _protokoll(s)["psv_prozesse"]
    assert feld["lesbar"] is False and feld["pids"] == []  # type: ignore[index]


def test_unerwarteter_fehler_des_lesers_blockiert_nicht(tmp_path: Path) -> None:
    s = _sitzung(tmp_path, Zaehler(RuntimeError("kaputt")))
    s.starte("d")
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert "RuntimeError" in str(_protokoll(s)["psv_prozesse"]["grund"])  # type: ignore[index]


def test_prozessname_aus_konfiguration(tmp_path: Path) -> None:
    s = _sitzung(
        tmp_path, Zaehler([("Mein.exe", 1), ("Mein.exe", 2), ("PSV.exe", 3)]), name="Mein.exe"
    )
    stand = s.pruefe_psv_prozesse()
    assert stand is not None and stand.pids == (1, 2)


def test_ohne_leser_oder_ohne_echte_psv_keine_pruefung_und_kein_feld(tmp_path: Path) -> None:
    zaehler = Zaehler(ZWEI)
    ohne_leser = _sitzung(tmp_path / "a", None)
    assert ohne_leser.pruefe_psv_prozesse() is None
    ohne_psv = _sitzung(tmp_path / "b", zaehler, pflicht=False)  # Simulator: nicht die echte PSV
    assert ohne_psv.pruefe_psv_prozesse() is None
    for s in (ohne_leser, ohne_psv):
        s.starte("d")
        s.verarbeite()
        assert s.zustandsbild().psv_prozess_warnung is None
        assert "psv_prozesse" not in _protokoll(s)
    assert zaehler.aufrufe == 0


def test_warnung_gilt_bis_zum_naechsten_start(tmp_path: Path) -> None:
    zaehler = Zaehler(ZWEI)
    s = _sitzung(tmp_path, zaehler)
    s.starte("d")
    s.verarbeite()
    assert s.zustandsbild().psv_prozess_warnung is not None
    zaehler.eintraege = EIN
    s.zuruecksetzen()
    s.starte("d2")
    s.verarbeite()
    assert s.zustandsbild().psv_prozess_warnung is None


def test_schema_bleibt_4_alte_protokolle_ohne_feld_bleiben_lesbar(tmp_path: Path) -> None:
    assert SCHEMA_VERSION == 4 and "psv_prozesse" in OPTIONALE_FELDER
    s = _sitzung(tmp_path, None)
    s.starte("d")
    s.verarbeite()
    ordner = Path(s.zustandsbild().durchgangsordner or "")
    ohne = lese_messprotokoll(next(ordner.glob("*.protokoll.json")))
    assert "psv_prozesse" not in ohne
    s2 = _sitzung(tmp_path / "z", Zaehler(ZWEI))
    s2.starte("d")
    s2.verarbeite()
    ordner2 = Path(s2.zustandsbild().durchgangsordner or "")
    mit = lese_messprotokoll(next(ordner2.glob("*.protokoll.json")))
    assert mit["schema_version"] == 4 and mit["psv_prozesse"]["pids"] == [8932, 9992]  # type: ignore[index]


def test_protokoll_enthaelt_nur_name_und_zahlen(tmp_path: Path) -> None:
    s = _sitzung(tmp_path, Zaehler(OSError("C:/Users/jakob/geheim")))
    s.starte("d")
    s.verarbeite()
    text = json.dumps(_protokoll(s)["psv_prozesse"])
    assert "jakob" not in text and "Users" not in text


# --- GUI #11: Prüfung im Hintergrund, Ergebnis wird übernommen ------------------------------


def test_psv_prozess_pruefung_liefert_leser_und_namen_nur_mit_echter_psv(tmp_path: Path) -> None:
    """S8: ohne Leser oder ohne Sperrpflicht (Simulator) gibt es keine Prüfung, keinen Prozess."""
    leser = Zaehler(ZWEI)
    s = _sitzung(tmp_path / "a", leser, name="PSV2.exe")
    assert s.psv_prozess_pruefung() == (leser, "PSV2.exe")
    assert _sitzung(tmp_path / "b", None).psv_prozess_pruefung() is None
    assert _sitzung(tmp_path / "c", leser, pflicht=False).psv_prozess_pruefung() is None
    assert leser.aufrufe == 0  # die Abfrage selbst liest nie


def test_starte_mit_ergebnis_liest_die_liste_nicht_erneut_pids_vom_klick(tmp_path: Path) -> None:
    """S3: Das übergebene Ergebnis (PIDs vom Klick) steht im Protokoll; der Leser läuft nicht."""
    leser = Zaehler([("PSV.exe", 111)])  # würde „1 Prozess“ liefern
    s = _sitzung(tmp_path, leser)
    klick = pruefe_psv_prozesse(Zaehler(ZWEI), "PSV.exe")  # Ergebnis der Prüfung vom Klick
    s.hole_ereignisse()
    s.starte("d", psv_prozesse=klick)
    ereignisse = [e for e in s.hole_ereignisse() if e.art == "psv_prozesse_warnung"]
    assert len(ereignisse) == 1 and "2 PSV-Prozesse (PIDs 8932, 9992)" in ereignisse[0].text
    s.verarbeite()
    assert leser.aufrufe == 0
    feld = _protokoll(s)["psv_prozesse"]
    assert feld == {"prozessname": "PSV.exe", "pids": [8932, 9992], "lesbar": True, "grund": None}


def test_starte_ohne_parameter_prueft_wie_bisher_genau_einmal(tmp_path: Path) -> None:
    leser = Zaehler(ZWEI)
    s = _sitzung(tmp_path, leser)
    s.starte("d")
    s.verarbeite()
    assert leser.aufrufe == 1
    assert _protokoll(s)["psv_prozesse"]["pids"] == [8932, 9992]  # type: ignore[index]


def test_starte_mit_none_gilt_als_nicht_geprueft_kein_feld_kein_lesen(tmp_path: Path) -> None:
    leser = Zaehler(ZWEI)
    s = _sitzung(tmp_path, leser)
    s.starte("d", psv_prozesse=None)
    s.verarbeite()
    assert leser.aufrufe == 0 and "psv_prozesse" not in _protokoll(s)


def test_nicht_lesbares_ergebnis_vom_klick_warnt_und_blockiert_nicht(tmp_path: Path) -> None:
    s = _sitzung(tmp_path, Zaehler(ZWEI))
    stand = ProzessStand(prozessname="PSV.exe", lesbar=False, grund="Prüfung nicht rechtzeitig")
    s.hole_ereignisse()
    s.starte("d", psv_prozesse=stand)
    ereignisse = [e for e in s.hole_ereignisse() if e.art == "psv_prozesse_warnung"]
    assert len(ereignisse) == 1 and "nicht lesbar (Prüfung nicht rechtzeitig)" in ereignisse[0].text
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _protokoll(s)["psv_prozesse"]["lesbar"] is False  # type: ignore[index]


def test_s6_abweichende_betriebsart_verwirft_den_start_auch_mit_ergebnis(tmp_path: Path) -> None:
    """S6: Der Schnappschuss des Klicks gilt weiter; es startet nichts und nichts wird gelesen."""
    leser = Zaehler(ZWEI)
    s = _sitzung(tmp_path, leser)
    klick = pruefe_psv_prozesse(Zaehler(ZWEI), "PSV.exe")
    with pytest.raises(ValueError, match="Start verworfen: Betriebsart"):
        s.starte("d", psv_prozesse=klick, erwartete_betriebsart=Betriebsart.TROCKENLAUF)
    assert leser.aufrufe == 0 and s.zustandsbild().durchgangsordner is None
