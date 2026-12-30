"""A3: Messprotokoll Schema 4 aus Skript- und Oberflächenweg (``anregung``, ``einstellungen``).

Lesbarkeit der Schemata 2, 3 und 4, Git-Hash und Dirty-Behandlung, Probe über mehrere
Verbindungen. Quelle der Proben ist immer der Simulator.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import pytest
from integration_hilfen import (
    GIT_DIRTY,
    GIT_UNBEKANNT,
    Aufbau,
    baue,
    set_datei,
    setze,
    warte,
)

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.domaene import Messung
from ldv_automation.geraet.simulator import LadeFehler
from ldv_automation.protokoll.ablage import sha256_datei
from ldv_automation.protokoll.messprotokoll import (
    FELDER_AB_SCHEMA_3,
    FELDER_AB_SCHEMA_4,
    PFLICHTFELDER,
    lese_messprotokoll,
)
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.skript import an
from ldv_automation.sperre import ART_SKRIPT


def _protokolle(wurzel: Path) -> list[dict[str, Any]]:
    return [lese_messprotokoll(p) for p in sorted(wurzel.rglob("*.protokoll.json"))]


def _messe_ueber_fassade(a: Aufbau, name: str = "M1") -> dict[str, Any]:
    s = a.sitzung
    s.einfuegen(0, Messung(name=name, einstellungsdatei=None))
    s.starte(f"D-{name}")
    warte(a, lambda: s.zustandsbild().durchgang.value == "beendet")
    s.quittiere()
    warte(a, lambda: s.zustandsbild().durchgang.value == "bereit")
    return _protokolle(a.wurzel)[-1]


def _probe(a: Aufbau, auftrag: AnregungsAuftrag, grenze: float | None = 2.0) -> None:
    s = a.sitzung
    nr = s.probe_start(auftrag, amplitude_max_v=grenze)
    warte(a, lambda: s.zustandsbild().probe_befehle_fertig >= nr)
    if s.zustandsbild().probe_aktiv:
        nr = s.probe_stopp()
        warte(a, lambda: s.zustandsbild().probe_befehle_fertig >= nr)


def _vorbereiten(a: Aufbau, punkt: int = 2) -> None:
    setze(a, fft__linien=800)
    a.sitzung.setze_probe_messpunkt(punkt)


# --- anregung ---------------------------------------------------------------------------------


def test_ohne_probe_ist_anregung_null_im_pflichtfeld(tmp_path: Path) -> None:
    a = baue(tmp_path)
    protokoll = _messe_ueber_fassade(a)
    assert protokoll["schema_version"] == 4 and "anregung" in protokoll
    assert protokoll["anregung"] is None
    assert tuple(protokoll) == (*PFLICHTFELDER, "einstellungen")


def test_gesperrte_probe_steht_mit_grund_im_protokoll_der_naechsten_messung(
    tmp_path: Path,
) -> None:
    a = baue(tmp_path)
    _vorbereiten(a)
    _probe(a, AnregungsAuftrag(amplitude_v=1.0), grenze=None)
    protokoll = _messe_ueber_fassade(a)
    (probe,) = protokoll["anregung"]["proben"]
    assert probe["phase"] == "gesperrt" and probe["ok"] is False
    assert probe["code"] == "amplitude_max_fehlt" and "Amplitudengrenze" in probe["meldung"]
    assert probe["start_ergebnis"] is None and probe["stopp"] is None
    assert probe["messpunkt"] == 2 and probe["auftrag"]["amplitude_v"] == 1.0
    assert a.fabrik.anregungsaufrufe() == []


def test_mehrere_proben_stehen_der_reihe_nach_und_nur_der_aktuellen_verbindung(
    tmp_path: Path,
) -> None:
    a = baue(tmp_path)
    s = a.sitzung
    _vorbereiten(a, 1)
    _probe(a, AnregungsAuftrag(amplitude_v=0.5))
    _probe(a, AnregungsAuftrag(amplitude_v=1.5))  # derselbe Punkt, zweiter Versuch
    s.setze_probe_messpunkt(3)
    _probe(a, AnregungsAuftrag(amplitude_v=5.0))  # über der Grenze: gesperrt
    protokoll = _messe_ueber_fassade(a)
    proben = protokoll["anregung"]["proben"]
    assert [p["anfrage"] for p in proben] == [1, 3, 5]
    assert [(p["messpunkt"], p["phase"]) for p in proben] == [
        (1, "beendet"),
        (1, "beendet"),
        (3, "gesperrt"),
    ]
    assert [p["auftrag"]["amplitude_v"] for p in proben] == [0.5, 1.5, 5.0]
    assert "aeltere_proben_verworfen" not in protokoll["anregung"]
    # Trennen und Neuverbinden: die Proben der alten Verbindung gelten nicht mehr
    s.trenne()
    warte(a, lambda: not s.zustandsbild().verbunden)
    s.verbinde()
    warte(a, lambda: s.zustandsbild().verbunden)
    assert _messe_ueber_fassade(a, "M2")["anregung"] is None


def test_hinweise_der_proben_stehen_im_protokoll(tmp_path: Path) -> None:
    a = baue(tmp_path)
    _vorbereiten(a)
    _probe(a, AnregungsAuftrag(amplitude_v=1.0))
    anregung = _messe_ueber_fassade(a)["anregung"]
    assert anregung["hinweise"] and all(isinstance(h, str) for h in anregung["hinweise"])
    assert anregung["hinweise"] == anregung["proben"][0]["hinweise"]


# --- einstellungen ----------------------------------------------------------------------------


def test_einstellungen_und_anregung_gehoeren_zur_selben_verbindung(tmp_path: Path) -> None:
    a = baue(tmp_path)
    _vorbereiten(a)
    _probe(a, AnregungsAuftrag(amplitude_v=1.0))
    protokoll = _messe_ueber_fassade(a)
    felder = {z["schluessel"]: z for z in protokoll["einstellungen"]["angewendet"]["felder"]}
    assert felder["fft.linien"]["soll"] == 800 and felder["fft.linien"]["ist"] == 800
    assert protokoll["einstellungsdatei"] == {"pfad": None, "sha256": None, "quelle": "neu"}
    assert protokoll["einstellungen"]["hinweis"]
    json.dumps(protokoll, allow_nan=False)  # streng JSON, keine NaN/Inf


def test_ohne_gesetzte_einstellungen_steht_angewendet_null_mit_hinweis(tmp_path: Path) -> None:
    protokoll = _messe_ueber_fassade(baue(tmp_path))
    assert protokoll["einstellungen"]["angewendet"] is None
    assert protokoll["einstellungen"]["hinweis"]


# --- Zuletzt geladene .set im Hinweis (K-A3, ADR-036 Nachtrag 2026-12-10) ---------------------


def _lade(a: Aufbau, pfad: Path) -> None:
    nr = a.sitzung.lade_set_datei(pfad)
    warte(
        a,
        lambda: (le := a.sitzung.einstellungs_lesung()) is not None and le.anfrage == nr,
    )


def test_geladene_set_steht_mit_pfad_und_hash_im_hinweis_ohne_schemaaenderung(
    tmp_path: Path,
) -> None:
    a = baue(tmp_path)
    pfad = set_datei(tmp_path)
    _lade(a, pfad)
    protokoll = _messe_ueber_fassade(a)
    assert protokoll["einstellungsdatei"] == {"pfad": None, "sha256": None, "quelle": "neu"}
    hinweis = protokoll["einstellungen"]["hinweis"]
    assert str(pfad) in hinweis and sha256_datei(pfad) in hinweis
    assert "danach Einstellungen geändert" not in hinweis


def test_ohne_geladene_set_nennt_der_hinweis_keine_set(tmp_path: Path) -> None:
    hinweis = _messe_ueber_fassade(baue(tmp_path))["einstellungen"]["hinweis"]
    assert "geladene .set" not in hinweis and ".set geladen" not in hinweis


def test_nach_dem_setzen_lautet_der_hinweis_set_geladen_danach_geaendert(
    tmp_path: Path,
) -> None:
    a = baue(tmp_path)
    pfad = set_datei(tmp_path)
    _lade(a, pfad)
    setze(a, kanal__2__aktiv=False)
    hinweis = _messe_ueber_fassade(a)["einstellungen"]["hinweis"]
    assert ".set geladen, danach Einstellungen geändert" in hinweis and str(pfad) in hinweis


def test_nach_ladefehler_nennt_der_hinweis_keine_set(tmp_path: Path) -> None:
    a = baue(tmp_path, drehbuch=(LadeFehler(vorgang=1, text="kaputt"),))
    pfad = set_datei(tmp_path)
    _lade(a, pfad)  # Vorgang 0: gelingt
    _lade(a, pfad)  # Vorgang 1: schlägt fehl, Teilzustand
    lesung = a.sitzung.einstellungs_lesung()
    assert lesung is not None and not lesung.ok
    hinweis = _messe_ueber_fassade(a)["einstellungen"]["hinweis"]
    assert "geladene .set" not in hinweis and ".set geladen" not in hinweis


def test_nach_neu_verbinden_nennt_der_hinweis_die_set_nicht_mehr(tmp_path: Path) -> None:
    a = baue(tmp_path)
    _lade(a, set_datei(tmp_path))
    a.sitzung.trenne()
    warte(a, lambda: not a.sitzung.zustandsbild().verbunden)
    a.sitzung.verbinde()
    warte(a, lambda: a.sitzung.zustandsbild().verbunden)
    hinweis = _messe_ueber_fassade(a)["einstellungen"]["hinweis"]
    assert "geladene .set" not in hinweis


# --- Git-Hash und Dirty -----------------------------------------------------------------------


def test_git_stand_steht_im_protokoll_und_dirty_sperrt_die_probe_nicht(tmp_path: Path) -> None:
    a = baue(tmp_path, build=GIT_DIRTY)
    _vorbereiten(a)
    _probe(a, AnregungsAuftrag(amplitude_v=1.0))
    protokoll = _messe_ueber_fassade(a)
    assert protokoll["git_hash"] == "e" * 40 and protokoll["git_dirty"] is True
    (probe,) = protokoll["anregung"]["proben"]
    assert probe["phase"] != "gesperrt"  # SPERR-UMB-1 (S-04): nur Hinweis, keine Sperre
    assert any("git_dirty" in t for t in protokoll["einschraenkungen"])


def test_unbekannter_git_stand_steht_als_null_mit_grund_und_sperrt_die_probe_nicht(
    tmp_path: Path,
) -> None:
    build = BuildInfo(
        paket_version="0.2.0", git_hash=None, git_dirty=None, quelle="keine", grund="kein Git"
    )
    a = baue(tmp_path, build=build)
    _vorbereiten(a)
    _probe(a, AnregungsAuftrag(amplitude_v=1.0))
    protokoll = _messe_ueber_fassade(a)
    assert protokoll["git_hash"] is None and protokoll["git_dirty"] is None
    assert protokoll["git_hash_grund"] == "kein Git"
    (probe,) = protokoll["anregung"]["proben"]
    assert probe["phase"] != "gesperrt"
    assert any("unbekannt" in t for t in protokoll["einschraenkungen"])
    assert GIT_UNBEKANNT.git_dirty is None


# --- Lesbarkeit Schema 2, 3, 4 ----------------------------------------------------------------


def test_schema_2_3_4_sind_lesbar_aus_einem_echten_protokoll_abgeleitet(tmp_path: Path) -> None:
    a = baue(tmp_path)
    _vorbereiten(a)
    _probe(a, AnregungsAuftrag(amplitude_v=1.0))
    echt = _messe_ueber_fassade(a)
    assert lese_messprotokoll(next(a.wurzel.rglob("*.protokoll.json"))) == echt

    def schreibe(version: int) -> Path:
        daten = dict(echt)
        daten["schema_version"] = version
        if version < 4:
            for feld in FELDER_AB_SCHEMA_4:
                daten.pop(feld)
        if version < 3:
            for feld in FELDER_AB_SCHEMA_3:
                daten.pop(feld)
        pfad = tmp_path / f"alt{version}.protokoll.json"
        pfad.write_text(json.dumps(daten), encoding="utf-8")
        return pfad

    v4, v3, v2 = (cast("dict[str, Any]", lese_messprotokoll(schreibe(v))) for v in (4, 3, 2))
    assert "anregung" in v4 and v4["anregung"]["proben"]
    assert "anregung" not in v3 and v3["quelle"] == "oberflaeche"
    assert "anregung" not in v2 and "quelle" not in v2 and "skript" not in v2
    # Pflichtfelder werden nie ergänzt oder erraten
    assert "einstellungen" in v2 and "einstellungsdatei" in v2
    # Ein Schema-4-Protokoll ohne anregung ist unvollständig, eines mit Version 5 unlesbar
    daten = dict(echt)
    daten.pop("anregung")
    fehlt = tmp_path / "fehlt.protokoll.json"
    fehlt.write_text(json.dumps(daten), encoding="utf-8")
    with pytest.raises(ValueError, match="Pflichtfelder fehlen"):
        lese_messprotokoll(fehlt)
    neu = tmp_path / "v5.protokoll.json"
    neu.write_text(json.dumps({**echt, "schema_version": 5}), encoding="utf-8")
    with pytest.raises(ValueError, match="nicht lesbar"):
        lese_messprotokoll(neu)


def test_skriptbericht_liest_schema_4_mit_anregung(tmp_path: Path) -> None:
    a = baue(tmp_path, art=ART_SKRIPT, verbinden=False)
    skript = tmp_path / "s.py"
    skript.write_text("x = 1\n", encoding="utf-8")
    with an(a.sitzung, synchron=True, simulator=True, uhr=a.uhr, skript_pfad=skript) as s:
        s.setze_einstellungen(fft__linien=800)
        s.waehle_messpunkt(2)
        with s.probe(1.0, amplitude_max_v=2.0):
            pass
        s.messung("M1")
        bericht = s.messen()
        (protokoll,) = cast("list[dict[str, Any]]", bericht.lese_messprotokolle())
    assert protokoll["schema_version"] == 4 and protokoll["quelle"] == "skript"
    assert protokoll["skript"]["pfad"] == str(skript) and protokoll["skript"]["sha256"]
    assert protokoll["anregung"]["proben"][0]["phase"] == "beendet"
