"""Adapterausgabe und Protokollleser der Auswertung passen zusammen (REV-INT MINOR 1).

Der COM-Adapter (gegen den COM-Fake) schreibt den Einstellungsstand mit den Schlüsseln
``k<i>.name``, ``k<i>.aktiv`` und ``k<i>.fensterfunktion``; der Leser der Auswertung
(:func:`~ldv_automation.auswertung.annahmen_datei.lies_protokollangaben`) erwartet genau diese.
Ein Umbenennen auf einer Seite muss hier rot werden. Der Simulator nutzt ein anderes Schema
(``kanal.<i>.…``, Fenster als Text); das ist unten ausdrücklich festgehalten.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import pytest
from fake_psv_com import FakeBindung, Welt, baue_psv

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.auswertung import annahmen_datei as ad
from ldv_automation.auswertung.dateiangaben import (
    FENSTER_RECHTECK,
    STATUS_FENSTER_PROTOKOLL,
    Dateiangaben,
)
from ldv_automation.auswertung.export import sha256_datei
from ldv_automation.auswertung.laden import Geladen, lade_svd
from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration
from ldv_automation.protokoll.messprotokoll import einstellungsstand_zu_dict

SHA = "ab" * 32


def _adapterstand() -> dict[str, object]:
    welt = Welt()
    bindung = FakeBindung(baue_psv(welt), prozess=True)
    geraet = PsvComGeraet(
        bindung,
        ComKonfiguration(
            betriebsart=ComBetriebsart.MESSEN,
            messdaten_wurzel="/messdaten",
        ),
    )
    geraet.verbinde()
    return einstellungsstand_zu_dict(geraet.lies_einstellungsstand())


def _schreibe(pfad: Path, ist: Mapping[str, object], sha: str = SHA) -> Path:
    pfad.write_text(
        json.dumps({"messdatei_sha256": sha, "einstellungen_ist": ist}), encoding="utf-8"
    )
    return pfad


def test_adapterausgabe_wird_vom_leser_erkannt(tmp_path: Path) -> None:
    ist = _adapterstand()
    pfad = _schreibe(tmp_path / "a.protokoll.json", ist)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert hinweis == ""
    assert angaben is not None
    # Fake-Kanäle: „Vib 1“, „Vib 2“, beide aktiv, WindowFunction 7 (Fake-Wert)
    assert dict(angaben.fenster_codes) == {"Vib 1": 7, "Vib 2": 7}
    assert (angaben.mittelungsart, angaben.anzahl) == (2, 10)


def test_umbenanntes_fensterfeld_liefert_keine_codes_angaben_bleiben_nutzbar(
    tmp_path: Path,
) -> None:
    """Passende SHA-256, kein erkanntes Fenster: keine Codes; gemeldet wird je Dateikanal."""
    ist = _adapterstand()
    kanaele = ist["gruppen"]["kanaele"]  # type: ignore[index]
    umbenannt = {k.replace("fensterfunktion", "fensterart"): v for k, v in kanaele.items()}
    ist["gruppen"]["kanaele"] = umbenannt  # type: ignore[index]
    pfad = _schreibe(tmp_path / "a.protokoll.json", ist)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert hinweis == ""  # der Leser kennt die Dateikanäle nicht
    assert angaben is not None and not angaben.fenster_codes
    assert (angaben.mittelungsart, angaben.anzahl) == (2, 10)  # Rest bleibt lesbar


def test_simulatorschema_ist_anders_und_wird_gemeldet(tmp_path: Path) -> None:
    """Der Simulator schreibt ``kanal.<i>.…`` mit Fenstertext: der Leser erkennt dort nichts."""
    ist = {
        "gruppen": {
            "kanaele": {
                "kanal.0.name": "Vibrometer 3D",
                "kanal.0.aktiv": True,
                "kanal.0.fensterfunktion": "Rectangle",
            }
        }
    }
    pfad = _schreibe(tmp_path / "s.protokoll.json", ist)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is not None and not angaben.fenster_codes and hinweis == ""


def test_falsche_sha_bleibt_abgelehnt(tmp_path: Path) -> None:
    pfad = _schreibe(tmp_path / "a.protokoll.json", _adapterstand(), sha="cd" * 32)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is None and ad.HINWEIS_PROTOKOLL_SHA in hinweis


# --- Hinweis je Dateikanal (REV-KORR-INT MINOR 1 bis 3) --------------------------------------

DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
braucht_datei = pytest.mark.skipif(not DATEI.is_file(), reason="Beispieldatei nicht vorhanden")
KANAELE_DATEI = {"Vib X", "Vib Y", "Vib Z", "Ref1", "Ref2"}


def _lade(tmp_path: Path, ist: Mapping[str, object]) -> Geladen:
    """Beispieldatei mit einem Protokoll passender SHA-256 über den echten Ladeweg."""
    pfad = _schreibe(tmp_path / "x.protokoll.json", ist, sha=sha256_datei(DATEI))
    return lade_svd(DATEI, protokoll=pfad)


def _datei(g: Geladen) -> Dateiangaben:
    assert g.annahmen is not None and g.annahmen.datei is not None
    return g.annahmen.datei


def _hinweis_kanaele(g: Geladen) -> set[str] | None:
    """Die im Hinweis genannten Dateikanäle; ``None``, wenn es keinen Hinweis gibt."""
    texte = [h for h in _datei(g).hinweise if h.startswith(ad.HINWEIS_PROTOKOLL_OHNE_FENSTER)]
    assert len(texte) <= 1
    return {k.strip() for k in texte[0].split(": ")[-1].split(",")} if texte else None


def _mit_echten_namen(ist: dict[str, object]) -> dict[str, object]:
    """Der Fake nennt die Kanäle „Vib 1/2“; am Gerät heißen sie „Vibrometer 3D“/„Reference 1“."""
    kanaele = ist["gruppen"]["kanaele"]  # type: ignore[index]
    kanaele["k0.name"], kanaele["k1.name"] = "Vibrometer 3D", "Reference 1"
    return ist


@braucht_datei
def test_adapterstand_mit_echten_kanalnamen_liefert_fenster_von_vib_x_und_ref1(
    tmp_path: Path,
) -> None:
    g = _lade(tmp_path, _mit_echten_namen(_adapterstand()))
    for kanal in ("Vib X", "Vib Y", "Vib Z", "Ref1"):
        assert _datei(g).fenster[kanal].status == STATUS_FENSTER_PROTOKOLL
        assert _datei(g).fenster[kanal].code == 7
    # Ref2 steht nicht im Protokoll: nur er wird gemeldet
    assert _hinweis_kanaele(g) == {"Ref2"}


@braucht_datei
def test_namen_des_fakes_werden_je_dateikanal_gemeldet(tmp_path: Path) -> None:
    """„Vib 1/2“ gehören keiner Dateikanalgruppe an: alle Dateikanäle ohne Fenster aus Quelle 1."""
    g = _lade(tmp_path, _adapterstand())
    assert _hinweis_kanaele(g) == KANAELE_DATEI


@braucht_datei
@pytest.mark.parametrize("fall", ["feld_none", "code_99", "kanal_inaktiv", "alle_fehlen"])
def test_einzeln_fehlender_kanal_wird_gemeldet(tmp_path: Path, fall: str) -> None:
    ist = _mit_echten_namen(_adapterstand())
    k = ist["gruppen"]["kanaele"]  # type: ignore[index]
    if fall == "feld_none":
        k["k0.fensterfunktion"] = None  # COM-Fehler an diesem Feld
    elif fall == "code_99":
        k["k0.fensterfunktion"] = 99  # nicht in der Tabelle
    elif fall == "kanal_inaktiv":
        k["k0.aktiv"] = False
    else:
        k.clear()
    g = _lade(tmp_path, ist)
    erwartet = KANAELE_DATEI if fall == "alle_fehlen" else {"Vib X", "Vib Y", "Vib Z", "Ref2"}
    assert _hinweis_kanaele(g) == erwartet
    if fall != "alle_fehlen":
        assert _datei(g).fenster["Ref1"].status == STATUS_FENSTER_PROTOKOLL


@braucht_datei
def test_hinweis_widerspricht_nicht_dem_fenster_der_beispieldatei(tmp_path: Path) -> None:
    """Der Hinweis betrifft nur das Protokoll; die Beispieldatei legt das Fenster danach fest."""
    g = _lade(tmp_path, _adapterstand())
    texte = [h for h in _datei(g).hinweise if ad.HINWEIS_PROTOKOLL_OHNE_FENSTER in h]
    assert texte and "unbekannt" not in texte[0]
    assert all(f.status != STATUS_FENSTER_PROTOKOLL for f in _datei(g).fenster.values())
    assert _datei(g).fenster["Vib X"].code == FENSTER_RECHTECK


@braucht_datei
def test_abgelehntes_protokoll_wird_ueber_lade_svd_gemeldet(
    tmp_path: Path,
) -> None:
    """Weitergabe: ``lade_svd`` reicht die Meldungen aus ``protokoll_zur_messdatei`` weiter."""
    pfad = _schreibe(tmp_path / "x.protokoll.json", _adapterstand(), sha="cd" * 32)
    g = lade_svd(DATEI, protokoll=pfad)  # falsche SHA-256
    assert any(ad.HINWEIS_PROTOKOLL_SHA in h for h in _datei(g).hinweise)
    assert _hinweis_kanaele(g) is None  # abgelehntes Protokoll: nur der Ablehnungsgrund


def _simulatorstand() -> dict[str, object]:
    sim = Simulator(
        Testuhr().monotonic, betriebsart="simulator", konfiguration=SimulatorKonfiguration()
    )
    sim.verbinde()
    return einstellungsstand_zu_dict(sim.lies_einstellungsstand())


@braucht_datei
def test_echte_simulatorausgabe_hat_ein_anderes_schema_und_wird_gemeldet(tmp_path: Path) -> None:
    """Wird das Fensterfeld im Simulator umbenannt oder übernimmt er das Schema ``k<i>.``, ändert
    sich dieses Ergebnis und der Test wird rot (Absicht: der Leser muss dann neu bewertet werden).
    """
    ist = _simulatorstand()
    kanaele = ist["gruppen"]["kanaele"]  # type: ignore[index]
    assert "kanal.1.fensterfunktion" in kanaele and "k0.fensterfunktion" not in kanaele
    g = _lade(tmp_path, ist)
    assert _hinweis_kanaele(g) == KANAELE_DATEI


@braucht_datei
def test_widerspruechliche_codes_werden_als_nicht_eindeutig_gemeldet(tmp_path: Path) -> None:
    """Zwei aktive „Vibrometer …“-Kanäle mit verschiedenen Codes: „nicht eindeutig“."""
    ist = _adapterstand()
    k = ist["gruppen"]["kanaele"]  # type: ignore[index]
    k["k0.name"], k["k1.name"] = "Vibrometer 3D", "Vibrometer 3D B"
    k["k0.fensterfunktion"], k["k1.fensterfunktion"] = 7, 0
    g = _lade(tmp_path, ist)
    texte = _datei(g).hinweise
    mehr = [h for h in texte if h.startswith(ad.HINWEIS_PROTOKOLL_FENSTER_MEHRDEUTIG)]
    assert len(mehr) == 1 and mehr[0].endswith("Vib X, Vib Y, Vib Z")
    assert "nicht eindeutig" in mehr[0]
    # die übrigen Kanäle (Ref1, Ref2) stehen im Hinweis „keine bekannte Fensterfunktion“
    assert _hinweis_kanaele(g) == {"Ref1", "Ref2"}
