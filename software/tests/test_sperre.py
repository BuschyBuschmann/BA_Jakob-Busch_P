"""Betriebssperre Skript <-> Oberfläche (SK-2): Zustände, Halter, Verwaisung, Prozessgrenze."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

import ldv_automation
from ldv_automation.sperre import (
    ART_OBERFLAECHE,
    ART_SKRIPT,
    AUFHEBEN_BEFEHL,
    INHALT_BYTES,
    Betriebssperre,
    SperreBelegt,
    SperrHalter,
    SperrStand,
    SperrZustand,
    standard_pfad,
)

SRC = Path(ldv_automation.__file__).resolve().parent.parent


def _sperre(
    tmp_path: Path, art: str = ART_SKRIPT, skript: str | None = "C:/m/skript.py"
) -> Betriebssperre:
    return Betriebssperre(tmp_path / "s" / "betrieb.sperre", art, skript)


def test_ohne_datei_ist_frei_und_legt_nichts_an(tmp_path: Path) -> None:
    s = _sperre(tmp_path)
    assert s.pruefe().zustand is SperrZustand.FREI
    assert not (tmp_path / "s").exists()
    assert not s.haelt and s.halter is None


def test_halten_schreibt_halter_und_freigabe_schreibt_frei(tmp_path: Path) -> None:
    s = _sperre(tmp_path)
    s.halte()
    assert s.haelt
    daten = json.loads(s.pfad.read_text("utf-8"))
    assert daten["zustand"] == "gehalten"
    assert daten["art"] == ART_SKRIPT and daten["pid"] == os.getpid()
    assert daten["skript"] == "C:/m/skript.py" and daten["seit"] and daten["rechner"]
    assert len(s.pfad.read_bytes()) == INHALT_BYTES  # feste Länge: nie halb geschrieben
    halter = s.halter
    assert halter is not None and halter.pid == os.getpid()
    stand = s.pruefe()
    assert stand.zustand is SperrZustand.EIGENE and not stand.gesperrt
    s.halte()  # zweites Halten desselben Objekts: ohne Wirkung
    s.gib_frei()
    assert not s.haelt
    assert json.loads(s.pfad.read_text("utf-8"))["zustand"] == "frei"
    assert s.pruefe().zustand is SperrZustand.FREI
    s.gib_frei()  # idempotent


def test_oberflaeche_traegt_keinen_skriptpfad(tmp_path: Path) -> None:
    s = _sperre(tmp_path, ART_OBERFLAECHE, skript="ignoriert.py")
    s.halte()
    assert json.loads(s.pfad.read_text("utf-8"))["skript"] is None
    s.gib_frei()


def test_unbekannte_halterart_wird_abgelehnt(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Halterart"):
        Betriebssperre(tmp_path / "x", "jemand")


def test_zweiter_halter_bekommt_fremde_sperre_mit_halterangaben(tmp_path: Path) -> None:
    erster = _sperre(tmp_path, ART_SKRIPT, "C:/m/messung.py")
    erster.halte()
    zweiter = _sperre(tmp_path, ART_OBERFLAECHE)
    stand = zweiter.pruefe()
    assert stand.zustand is SperrZustand.FREMD and stand.gesperrt
    assert stand.halter is not None and stand.halter.art == ART_SKRIPT
    assert stand.halter.pid == os.getpid() and stand.halter.skript == "C:/m/messung.py"
    text = stand.text()
    assert "Skript läuft" in text and f"PID {os.getpid()}" in text and "C:/m/messung.py" in text
    with pytest.raises(SperreBelegt) as fehler:
        zweiter.halte()
    assert fehler.value.stand.zustand is SperrZustand.FREMD
    assert not zweiter.haelt
    erster.gib_frei()
    zweiter.halte()  # nach der Freigabe möglich
    assert zweiter.pruefe().zustand is SperrZustand.EIGENE
    # Rollen vertauscht: jetzt hält die Oberfläche, das Skript wird abgewiesen
    stand = erster.pruefe()
    assert stand.halter is not None and stand.halter.art == ART_OBERFLAECHE
    assert "Oberfläche ist verbunden" in stand.text()
    zweiter.gib_frei()


def test_fremde_sperre_ohne_lesbaren_halter_bleibt_gesperrt(tmp_path: Path) -> None:
    s = _sperre(tmp_path)
    s.halte()
    s.pfad.write_bytes(b"kein json".ljust(INHALT_BYTES))  # Inhalt beschädigt, Dateisperre lebt
    stand = _sperre(tmp_path, ART_OBERFLAECHE).pruefe()
    assert stand.zustand is SperrZustand.FREMD and stand.halter is None
    assert "Halter nicht lesbar" in stand.text()
    s.gib_frei()


def _beende_ohne_freigabe(s: Betriebssperre) -> None:
    """Wie ein hart beendeter Prozess: Dateisperre weg, Inhalt unverändert ``gehalten``."""
    fd = s._fd
    assert fd is not None
    s._fd = None
    s._halter = None
    os.close(fd)


def test_verwaiste_sperre_wird_nie_still_uebernommen(tmp_path: Path) -> None:
    """Prozess endet ohne Freigabe: Dateisperre weg, Inhalt sagt ``gehalten``."""
    s = _sperre(tmp_path, ART_SKRIPT, "C:/m/abgestuerzt.py")
    s.halte()
    _beende_ohne_freigabe(s)
    stand = _sperre(tmp_path, ART_OBERFLAECHE).pruefe()
    assert stand.zustand is SperrZustand.VERWAIST and stand.gesperrt
    assert stand.halter is not None and stand.halter.skript == "C:/m/abgestuerzt.py"
    text = stand.text()
    assert "verwaiste Sperre" in text and AUFHEBEN_BEFEHL in text and "C:/m/abgestuerzt.py" in text
    neu = _sperre(tmp_path, ART_OBERFLAECHE)
    with pytest.raises(SperreBelegt) as fehler:
        neu.halte()
    assert fehler.value.stand.zustand is SperrZustand.VERWAIST
    assert not neu.haelt
    # gezielt aufheben
    alt = neu.hebe_verwaiste_auf()
    assert alt is not None and alt.pid == os.getpid()
    assert neu.pruefe().zustand is SperrZustand.FREI
    neu.halte()
    neu.gib_frei()
    assert neu.hebe_verwaiste_auf() is None  # nichts mehr zu tun


def test_aufheben_ohne_verwaiste_sperre_und_ohne_datei(tmp_path: Path) -> None:
    s = _sperre(tmp_path)
    assert s.hebe_verwaiste_auf() is None  # keine Datei
    s.halte()
    s.gib_frei()
    assert s.hebe_verwaiste_auf() is None  # frei


def test_lebende_sperre_laesst_sich_nicht_aufheben(tmp_path: Path) -> None:
    halter = _sperre(tmp_path)
    halter.halte()
    andere = _sperre(tmp_path, ART_OBERFLAECHE)
    with pytest.raises(SperreBelegt) as fehler:
        andere.hebe_verwaiste_auf()
    assert fehler.value.stand.zustand is SperrZustand.FREMD
    with pytest.raises(SperreBelegt) as eigene:
        halter.hebe_verwaiste_auf()  # auch die eigene nicht
    assert eigene.value.stand.zustand is SperrZustand.EIGENE
    assert json.loads(halter.pfad.read_text("utf-8"))["zustand"] == "gehalten"
    halter.gib_frei()


def test_nicht_zugaengliche_sperrdatei_gilt_als_gesperrt(tmp_path: Path) -> None:
    datei = tmp_path / "keinordner"
    datei.write_text("x")
    s = Betriebssperre(datei / "betrieb.sperre", ART_SKRIPT)  # Elternteil ist eine Datei
    with pytest.raises(SperreBelegt) as fehler:
        s.halte()
    assert fehler.value.stand.zustand is SperrZustand.UNKLAR and fehler.value.stand.gesperrt
    assert "nicht prüfbar" in fehler.value.stand.text()
    # prüfen: Datei vorhanden, aber nicht als Datei öffenbar (Ordner)
    ordner = tmp_path / "verzeichnis"
    ordner.mkdir()
    t = Betriebssperre(ordner, ART_SKRIPT)
    assert t.pruefe().zustand is SperrZustand.UNKLAR
    with pytest.raises(SperreBelegt):
        t.hebe_verwaiste_auf()


def test_standard_pfad_liegt_im_benutzerordner_nicht_im_messdatenordner() -> None:
    win = standard_pfad({"LOCALAPPDATA": "C:/Users/x/AppData/Local"}, "win32")
    assert win == Path("C:/Users/x/AppData/Local") / "ldv_automation" / "betrieb.sperre"
    xdg = standard_pfad({"XDG_STATE_HOME": "/zustand"}, "linux")
    assert xdg == Path("/zustand/ldv_automation/betrieb.sperre")
    assert standard_pfad({}, "linux").parts[-3:] == ("state", "ldv_automation", "betrieb.sperre")
    assert standard_pfad({}, "win32").parts[-4:-1] == ("AppData", "Local", "ldv_automation")
    assert standard_pfad() == standard_pfad(os.environ, sys.platform)


def test_halter_und_stand_texte() -> None:
    s = SperrHalter(art=ART_SKRIPT, pid=7, seit="2026-12-01T10:00:00+01:00", skript=None)
    assert "Skriptpfad unbekannt" in s.beschreibung()
    assert SperrStand(zustand=SperrZustand.FREI).text() == "Keine Sperre gehalten."
    assert not SperrStand(zustand=SperrZustand.FREI).gesperrt
    assert "von diesem Prozess" in SperrStand(zustand=SperrZustand.EIGENE).text()
    assert "unbekannter Halter" in SperrStand(zustand=SperrZustand.VERWAIST).text()


def test_sperre_wirkt_ueber_die_prozessgrenze(tmp_path: Path) -> None:
    """Ein echter zweiter Prozess hält die Sperre; nach seinem Ende ist sie verwaist."""
    pfad = tmp_path / "p" / "betrieb.sperre"
    code = textwrap.dedent(
        f"""
        import sys, time
        from pathlib import Path
        from ldv_automation.sperre import Betriebssperre, ART_SKRIPT
        s = Betriebssperre(Path({str(pfad)!r}), ART_SKRIPT, "kind.py")
        s.halte()
        print("bereit", flush=True)
        sys.stdin.readline()
        if sys.argv[1] == "frei":
            s.gib_frei()
        """
    )
    for ende in ("frei", "hart"):
        kind = subprocess.Popen(
            [sys.executable, "-I", "-c", code, ende],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            env={"PYTHONPATH": str(SRC)},
        )
        try:
            assert kind.stdout is not None and kind.stdin is not None
            assert kind.stdout.readline().strip() == "bereit"
            ich = Betriebssperre(pfad, ART_OBERFLAECHE)
            stand = ich.pruefe()
            assert stand.zustand is SperrZustand.FREMD
            assert stand.halter is not None and stand.halter.pid == kind.pid
            assert stand.halter.skript == "kind.py"
            with pytest.raises(SperreBelegt):
                ich.halte()
            if ende == "hart":
                kind.kill()  # Absturz: kein gib_frei
                kind.wait(10)
            else:
                kind.stdin.write("\n")
                kind.stdin.flush()
                kind.wait(10)
        finally:
            if kind.poll() is None:  # pragma: no cover - nur bei Testfehler
                kind.kill()
        if ende == "frei":
            assert ich.pruefe().zustand is SperrZustand.FREI
        else:
            stand = ich.pruefe()
            assert stand.zustand is SperrZustand.VERWAIST
            assert stand.halter is not None and stand.halter.pid == kind.pid
            assert ich.hebe_verwaiste_auf() is not None
        assert ich.pruefe().zustand is SperrZustand.FREI


def test_unvollstaendige_halterangaben_ergeben_keinen_halter() -> None:
    from ldv_automation.sperre import _halter_aus

    ok = {"art": "skript", "pid": 7, "seit": "t", "skript": "x.py", "rechner": "r"}
    assert _halter_aus(ok) is not None
    assert _halter_aus({**ok, "pid": True}) is None
    assert _halter_aus({**ok, "pid": "7"}) is None
    assert _halter_aus({**ok, "art": 3}) is None
    assert _halter_aus({**ok, "seit": None}) is None
    h = _halter_aus({**ok, "skript": 5, "rechner": None})
    assert h is not None and h.skript is None and h.rechner == ""


def test_sehr_langer_skriptpfad_wird_gekuerzt_und_der_halter_bleibt_lesbar(tmp_path: Path) -> None:
    lang = "C:/" + "ordner/" * 400 + "skript.py"
    s = Betriebssperre(tmp_path / "betrieb.sperre", ART_SKRIPT, lang)
    s.halte()
    stand = Betriebssperre(tmp_path / "betrieb.sperre", ART_OBERFLAECHE).pruefe()
    assert stand.zustand is SperrZustand.FREMD and stand.halter is not None
    assert stand.halter.skript is not None and stand.halter.skript.endswith("skript.py")
    assert len(stand.halter.skript) < len(lang)
    s.gib_frei()


def test_fehler_beim_schreiben_oder_lesen_gelten_als_gesperrt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ldv_automation.sperre as modul

    s = _sperre(tmp_path)

    def kaputt(*_a: object, **_k: object) -> None:
        raise OSError("Platte voll")

    monkeypatch.setattr(modul, "_schreibe_fd", kaputt)
    with pytest.raises(SperreBelegt) as fehler:
        s.halte()
    assert fehler.value.stand.zustand is SperrZustand.UNKLAR and "Platte voll" in str(fehler.value)
    assert not s.haelt
    monkeypatch.undo()
    # eine Datei ist da (halte oben hat sie angelegt); Lesen scheitert
    monkeypatch.setattr(modul, "_lies_fd", kaputt)
    stand = s.pruefe()
    assert stand.zustand is SperrZustand.UNKLAR and "Platte voll" in stand.text()
    with pytest.raises(SperreBelegt) as aufheben:
        s.hebe_verwaiste_auf()
    assert aufheben.value.stand.zustand is SperrZustand.UNKLAR
    monkeypatch.undo()
    # die Sperrdatei verschwindet, während sie als belegt gilt: Halter nicht lesbar
    halter = _sperre(tmp_path)
    halter.halte()
    fremd = _sperre(tmp_path, ART_OBERFLAECHE)
    monkeypatch.setattr(Path, "read_bytes", lambda _self: (_ for _ in ()).throw(OSError("weg")))
    stand = fremd.pruefe()
    assert stand.zustand is SperrZustand.FREMD and stand.halter is None
    monkeypatch.undo()
    halter.gib_frei()
