"""R-091 (PL-090 M5): Messung ohne .set (optionale Einstellungsdatei, ADR-036), Simulator."""

from __future__ import annotations

import json
from pathlib import Path

from ablauf_hilfen import Aufbau, aufbau, messung

from ldv_automation.ablauf.geraetestand import pfad_schluessel
from ldv_automation.ablauf.steuerung import (
    EINSTELLUNGEN_HINWEIS_OHNE_SET,
    QUELLE_EINSTELLUNGEN_NEU,
    QUELLE_EINSTELLUNGEN_SET,
    DurchgangZustand,
)
from ldv_automation.domaene import Messung, ParameterWert
from ldv_automation.domaene.eintraege import MessungZustand


def _ohne_set(name: str, parameter: dict[str, ParameterWert] | None = None) -> Messung:
    return Messung(name=name, einstellungsdatei=None, parameter=parameter or {})


def _aufrufe(a: Aufbau, name: str) -> int:
    return sum(1 for n, _ in a.sim.aufrufe if n == name)


def _protokoll(a: Aufbau) -> dict[str, object]:
    daten = json.loads(next(a.ordner().glob("*.protokoll.json")).read_text("utf-8"))
    assert isinstance(daten, dict)
    return daten


def test_a1_trockenlauf_ohne_set_laeuft_durch_und_laedt_nichts(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_ohne_set("M1")])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.BEENDET
    assert _aufrufe(a, "lade_einstellungen") == 0
    p = _protokoll(a)
    assert p["fehler"] is None
    assert p["einstellungsdatei"] == {
        "pfad": None,
        "sha256": None,
        "quelle": QUELLE_EINSTELLUNGEN_NEU,
    }
    ist = p["einstellungen_ist"]
    assert isinstance(ist, dict) and isinstance(ist.get("gruppen"), dict)  # Ist-Stand vollständig
    assert p["schema_version"] == 4
    json.dumps(p, allow_nan=False)


def test_a2_gesetzte_einstellungen_bleiben_und_stehen_im_protokoll(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_ohne_set("M1")])
    a.steuerung.setze_einstellungen({"fft.linien": 800, "kanal.2.aktiv": False})
    a.steuerung.schritt()
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    assert _aufrufe(a, "lade_einstellungen") == 0
    p = _protokoll(a)
    gruppen = p["einstellungen_ist"]["gruppen"]  # type: ignore[index]
    assert gruppen["fft"]["linien"] == 800
    feld = p["einstellungen"]
    assert isinstance(feld, dict)
    assert feld["hinweis"] == EINSTELLUNGEN_HINWEIS_OHNE_SET
    assert "nicht aus einer .set" in feld["hinweis"]
    assert feld["angewendet"]["status"] == "gesetzt"
    assert "nicht aus einer Einstellungsdatei" in p["abgleich"]["hinweis"]  # type: ignore[index]


def test_a3_parameter_gelten_auch_ohne_set(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_ohne_set("M1", {"fft.linien": 1600})])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    p = _protokoll(a)
    assert p["einstellungen_ist"]["gruppen"]["fft"]["linien"] == 1600  # type: ignore[index]
    zeilen = p["geaenderte_parameter"]
    assert isinstance(zeilen, list)
    assert any(z["schluessel"] == "fft.linien" and z["ist"] == 1600 for z in zeilen)


def test_a4_echte_messung_ohne_set_schreibt_messdatei(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_ohne_set("M1")])
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.warteschlange.eintraege()[0].zustand is MessungZustand.FERTIG
    assert _aufrufe(a, "lade_einstellungen") == 0
    assert _protokoll(a)["einstellungsdatei"]["quelle"] == "neu"  # type: ignore[index]


def test_mit_set_hat_quelle_set_und_unveraenderten_hinweis(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    d = _protokoll(a)["einstellungsdatei"]
    assert isinstance(d, dict)
    assert d["quelle"] == QUELLE_EINSTELLUNGEN_SET
    assert d["pfad"] and isinstance(d["sha256"], str) and len(d["sha256"]) == 64


def test_set_pflicht_bleibt_wenn_pfad_angegeben(tmp_path: Path) -> None:
    fehlt = Messung(name="M1", einstellungsdatei=str(tmp_path / "gibt_es_nicht.set"))
    a = aufbau(tmp_path, [fehlt])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    p = _protokoll(a)
    assert "fehlt" in json.dumps(p["fehler"])
    assert p["einstellungsdatei"]["quelle"] == "set"  # type: ignore[index]


def test_a5_hinweis_ohne_set_auch_ohne_setze_einstellungen(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_ohne_set("M1")])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    feld = _protokoll(a)["einstellungen"]
    assert isinstance(feld, dict)
    assert feld["hinweis"] == EINSTELLUNGEN_HINWEIS_OHNE_SET
    assert feld["angewendet"] is None  # setze_einstellungen lief nie


def test_a6_set_messung_nach_ohne_set_messung_im_selben_durchgang(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_ohne_set("M1"), messung(tmp_path, "M2")])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.BEENDET
    assert _aufrufe(a, "lade_einstellungen") == 1  # nur die zweite Messung lädt
    protokolle = {
        p["name"]: p
        for p in (
            json.loads(f.read_text("utf-8")) for f in sorted(a.ordner().glob("*.protokoll.json"))
        )
    }
    m1, m2 = protokolle["M1"], protokolle["M2"]
    assert m1["einstellungsdatei"]["quelle"] == QUELLE_EINSTELLUNGEN_NEU
    assert m2["einstellungsdatei"]["quelle"] == QUELLE_EINSTELLUNGEN_SET
    assert m2["einstellungsdatei"]["pfad"] and len(m2["einstellungsdatei"]["sha256"]) == 64
    assert m1["fehler"] is None and m2["fehler"] is None
    # Kenntnis (Messpunkte/Generator) stammt nur von der .set-Messung
    assert m2["messpunkte_anzahl"] is not None
    stand = a.steuerung.momentaufnahme()
    assert list(stand.einstellungs_kenntnis) == [pfad_schluessel(str(tmp_path / "basis.set"))]
