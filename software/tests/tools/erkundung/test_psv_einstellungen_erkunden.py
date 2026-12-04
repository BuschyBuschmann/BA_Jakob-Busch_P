"""Tests für ``psv_einstellungen_erkunden`` (M0, PL-090) gegen ein Fake-PSV, ohne Hardware."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, ClassVar

import psv_einstellungen_erkunden as m
import pytest


class Fake:
    """Fake-COM-Objekt: liest aus ``werte``, protokolliert jede Zuweisung (muss leer bleiben)."""

    zuweisungen: ClassVar[list[str]] = []

    def __init__(self, werte: dict[str, Any], items: list[Any] | None = None) -> None:
        object.__setattr__(self, "_w", werte)
        object.__setattr__(self, "_items", items)

    def __getattr__(self, name: str) -> Any:
        if name == "Count" and self._items is not None:
            return len(self._items)
        if name in self._w:
            wert = self._w[name]
            if isinstance(wert, Exception):
                raise wert
            return wert
        raise AttributeError(name)

    def __setattr__(self, name: str, value: Any) -> None:
        Fake.zuweisungen.append(name)

    def Item(self, i: int) -> Any:  # noqa: N802 - COM-Name
        assert self._items is not None
        return self._items[i - self._basis()]

    def _basis(self) -> int:
        return int(self._w.get("_basis", 1))


def _kanal(i: int) -> Fake:
    return Fake(
        {
            "Name": f"Kanal{i}",
            "Unit": "m/s² / V",
            "Calibration": 987.91,
            "WindowFunction": 0,
            "WindowFunctionParams": (10.0, 5.0, 4.0),
            "InputRange": OSError("Der Kanal unterstützt keinen Eingangsbereich."),
            "DigitalFilter": Fake({"Quality": 3}),
        }
    )


def _vib_settings() -> Fake:
    rng = Fake({"Name": "1000 mm/s", "_basis": 0}, items=None)
    quantity = Fake({"Range": "1000 mm/s", "Ranges": Fake({}, items=[rng, rng])})
    return Fake({"QuantitySettings": quantity})


def _psv() -> Fake:
    props = Fake(
        {
            "HasGeneralProperties": True,
            "GeneralProperties": Fake({"AutoRemeasure": False}),
            "HasFftProperties": True,
            "FftProperties": Fake({"Bandwidth": 5000.0, "Overlap": 0}),
            "HasTriggerProperties": False,
            "HasChannelsProperties": True,
            "ChannelsProperties": Fake({}, items=[_kanal(1), _kanal(2)]),
            "HasGeneratorsProperties": True,
            "GeneratorsProperties": Fake(
                {},
                items=[
                    Fake(
                        {
                            "Amplitude": 1.0,
                            "Waveform": Fake({"Type": 0}),
                            "Offset": RuntimeError("n.v."),
                        }
                    )
                ],
            ),
            "HasVibrometersProperties": True,
            "VibrometersProperties": Fake(
                {}, items=[Fake({"VibControllerSettings": _vib_settings()})]
            ),
        }
    )
    controller = Fake({"Settings": _vib_settings(), "_basis": 0})
    gruppe = Fake({"Controllers": Fake({"_basis": 0}, items=[controller])})
    infos = Fake({"HasVibrometers": True, "Vibrometers": Fake({}, items=[gruppe])})
    acq = Fake(
        {"State": 0, "Mode": 1, "GeneratorsOn": False, "ActiveProperties": props, "Infos": infos}
    )
    app = Fake({"Version": "x", "Mode": 1, "Acquisition": acq})

    class Inst(Fake):
        def GetApplication(self, start: bool) -> Fake:  # noqa: N802
            assert start is False
            return app

    return Inst({"IsRunning": True})


def _env(laeuft: bool | None = True) -> m.Umgebung:
    progids = [{"progid": "PolyDigitalFilters.DigitalFilterLowpass.1", "clsid": "{X}"}]
    return m.Umgebung(
        host="TESTPC",
        psv_laeuft=lambda: laeuft,
        dispatch=lambda p: _psv(),
        progids=lambda praefixe: progids,
    )


def _bericht(ordner: Path) -> dict[str, Any]:
    dateien = list(ordner.glob("*.json"))
    assert len(dateien) == 1
    daten: dict[str, Any] = json.loads(dateien[0].read_text(encoding="utf-8"))
    return daten


def test_trockenlauf_liest_werte_und_fehler(tmp_path: Path) -> None:
    Fake.zuweisungen.clear()
    assert m.main(["--out", str(tmp_path)], _env()) == 0
    b = _bericht(tmp_path)
    assert b["status"] == "vollstaendig"
    e = {x["pfad"]: x for x in b["eintraege"]}
    assert e["Kanal 1.WindowFunctionParams"]["wert"] == [10.0, 5.0, 4.0]
    assert e["Kanal 2.Calibration"]["wert"] == 987.91
    assert "unterstützt keinen" in e["Kanal 1.InputRange"]["fehler"]
    assert e["Kanal 1.DigitalFilter.Quality"]["wert"] == 3
    assert e["Kanal 1.ShortName"]["fehler"].startswith("AttributeError")
    assert e["Generator 1.Offset"]["fehler"].startswith("RuntimeError")
    assert e["GeneralProperties.AutoRemeasure"]["wert"] is False
    assert e["HasTriggerProperties"]["wert"] is False
    assert not any(p.startswith("TriggerProperties") for p in e)
    # Beide Vibrometerwege nebeneinander
    abschnitte = {x["abschnitt"] for x in b["eintraege"]}
    assert "Vibrometer Weg A (VibControllerSettings)" in abschnitte
    assert "Vibrometer Weg B (Controller.Settings)" in abschnitte
    assert any(p.endswith("QuantitySettings.Range") for p in e)
    assert b["progids"][0]["progid"].startswith("PolyDigitalFilters")
    assert Fake.zuweisungen == []
    assert list(tmp_path.glob("*.md"))
    assert "Kanal 1.InputRange" in next(tmp_path.glob("*.md")).read_text(encoding="utf-8")


def test_kein_psv_prozess_legt_kein_objekt_an(tmp_path: Path) -> None:
    def verboten(progid: str) -> Any:
        raise AssertionError("Dispatch darf nicht laufen")

    env = _env(laeuft=False)
    env.dispatch = verboten
    assert m.main(["--out", str(tmp_path)], env) == 3
    assert _bericht(tmp_path)["status"] == "psv_nicht_bereit"


def test_ausgabeordner_pycharmproject_abgelehnt(tmp_path: Path) -> None:
    ziel = tmp_path / "PyCharmProject" / "x"
    assert m.main(["--out", str(ziel)], _env()) == 2
    assert not ziel.exists()


def test_bestehende_dateien_werden_nicht_ueberschrieben(tmp_path: Path) -> None:
    assert m.main(["--out", str(tmp_path)], _env()) == 0
    erste = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert m.main(["--out", str(tmp_path)], _env()) == 0
    assert len(list(tmp_path.glob("*.json"))) >= 1
    for name, inhalt in erste.items():
        assert (tmp_path / name).read_bytes() == inhalt


def test_lesend_verweigert_schreiben_und_unbekanntes() -> None:
    Fake.zuweisungen.clear()
    obj = Fake({"Version": "x", "Start": 1})
    proxy = m.Lesend(obj, "App")
    assert proxy.Version == "x"
    with pytest.raises(m.VerweigertError):
        proxy.Version = "y"
    with pytest.raises(m.VerweigertError):
        del proxy.Version
    with pytest.raises(m.VerweigertError):
        _ = proxy.Start
    with pytest.raises(m.VerweigertError):
        proxy.Item(-1)
    with pytest.raises(m.VerweigertError):
        proxy.Item(True)
    with pytest.raises(m.VerweigertError):
        proxy.GetApplication(True)
    with pytest.raises(m.VerweigertError):
        proxy.GetApplication(0)
    assert Fake.zuweisungen == []


def test_statisch_keine_schreib_oder_startaufrufe() -> None:
    quelle = Path(m.__file__).read_text(encoding="utf-8")
    baum = ast.parse(quelle)
    verboten_namen = {"setattr", "delattr", "exec", "eval"}
    verboten_methoden = {
        "Save", "Load", "Start", "Stop", "Validate", "Calculate", "Scan", "SetLaserOn",
        "SetSelectedMeasPoints", "LoadAmplitudeCorrectionData", "WriteLaserOn",
    }  # fmt: skip
    for knoten in ast.walk(baum):
        if isinstance(knoten, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            ziele = knoten.targets if isinstance(knoten, ast.Assign) else [knoten.target]
            for ziel in ziele:
                # Attribute nur auf ``self`` (eigene Klassen); Subscript nur auf Python-Dicts.
                if isinstance(ziel, ast.Subscript):
                    # Index-Zuweisung nur auf eigene Dicts, nie auf COM-Objekte.
                    assert isinstance(ziel.value, ast.Name) and ziel.value.id in {
                        "bericht",
                        "eintrag",
                    }
                if isinstance(ziel, ast.Attribute):
                    assert isinstance(ziel.value, ast.Name) and ziel.value.id == "self", ast.dump(
                        ziel
                    )
        if isinstance(knoten, ast.Attribute) and knoten.attr == "_obj":
            # Zugriff auf das rohe COM-Objekt nur innerhalb von ``Lesend`` (self._obj).
            assert isinstance(knoten.value, ast.Name) and knoten.value.id == "self"
        if isinstance(knoten, ast.Delete):
            raise AssertionError("del nicht erlaubt")
        if isinstance(knoten, ast.Call):
            f = knoten.func
            if isinstance(f, ast.Name):
                assert f.id not in verboten_namen
            if isinstance(f, ast.Attribute):
                assert f.attr not in verboten_methoden
                assert not f.attr.startswith(("Write", "Set")), f.attr
    # Dynamisches getattr nur in den Lesefunktionen (Name kommt aus den Tabellen).
    erlaubt_in = {
        "__getattr__", "_methode", "aufruf", "lies_props", "lies_sektion", "lies_baum", "lies_psv",
        "_baumknoten", "lies_kanaele", "lies_generatoren", "lies_vibrometer", "lies_liste",
    }  # fmt: skip
    for funktion in ast.walk(baum):
        if isinstance(funktion, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for k in ast.walk(funktion):
                if (
                    isinstance(k, ast.Call)
                    and isinstance(k.func, ast.Name)
                    and k.func.id == "getattr"
                ):
                    assert funktion.name in erlaubt_in, funktion.name
    # Zuweisungsnamen und Methoden dürfen nur als Text in Docstrings/Tabellen vorkommen
    for name in verboten_methoden:
        assert name not in m.ERLAUBT


class Defekt(Fake):
    """Jeder nicht hinterlegte Name wirft einen COM-Fehler (statt AttributeError)."""

    def __getattr__(self, name: str) -> Any:
        if name in self._w:
            return super().__getattr__(name)
        raise OSError(f"COM-Fehler bei {name}")


def _defekt_psv(has_wahr: bool) -> Fake:
    namen = [n for n in m.ERLAUBT if n.startswith("Has")]
    props = Defekt(dict.fromkeys(namen, has_wahr))
    acq = Fake({"ActiveProperties": props, "Infos": Defekt({"HasVibrometers": has_wahr})})
    app = Fake({"Acquisition": acq})

    class Inst(Fake):
        def GetApplication(self, start: bool) -> Fake:  # noqa: N802
            return app

    return Inst({"IsRunning": True})


@pytest.mark.parametrize("has_wahr", [True, False])
def test_fehler_je_abschnitt_brechen_nicht_ab(tmp_path: Path, has_wahr: bool) -> None:
    env = _env()
    env.dispatch = lambda p: _defekt_psv(has_wahr)
    assert m.main(["--out", str(tmp_path)], env) == 0
    b = _bericht(tmp_path)
    assert b["status"] == "vollstaendig"
    assert any("fehler" in e for e in b["eintraege"])
    assert "FEHLER" in next(tmp_path.glob("*.md")).read_text(encoding="utf-8")


def test_dispatch_fehler_schreibt_bericht(tmp_path: Path) -> None:
    def kaputt(progid: str) -> Any:
        raise OSError("keine COM-Registrierung")

    env = _env()
    env.dispatch = kaputt
    assert m.main(["--out", str(tmp_path)], env) == 4
    b = _bericht(tmp_path)
    assert b["status"] == "fehler"
    assert "keine COM-Registrierung" in b["hinweis"]


def test_is_running_false(tmp_path: Path) -> None:
    env = _env()
    env.dispatch = lambda p: Fake({"IsRunning": False})
    assert m.main(["--out", str(tmp_path)], env) == 3
