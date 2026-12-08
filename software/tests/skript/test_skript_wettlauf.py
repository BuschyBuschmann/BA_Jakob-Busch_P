"""AN-FLAKY: Zustand und Ereignis der Steuerung sind nicht atomar (Thread-Betrieb).

``Steuerung._melde`` wird für den Wechsel in einen Wartezustand verzögert: Das Zustandsbild zeigt
den Wartezustand schon, das Ereignis ``durchgang_zustand`` kommt erst später. Die Antworten der
Skriptanbindung dürfen davon nicht abhängen (je Wartezustand eine Antwort, ein Rückruf).
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from skript_hilfen import set_datei
from test_skript_threads import _huelle, _langsam

from ldv_automation.geraet.simulator import StartFehler
from ldv_automation.skript import Anlass, Durchgang, FehlerPolitik, PausenPolitik, Politik

_WARTEND = ("wartet_auf_entscheidung", "wartet_auf_bestaetigung")


def _verzoegere_wartereignis(
    sitzung: object, monkeypatch: pytest.MonkeyPatch, dauer_s: float
) -> None:
    """Verzögert nur das Ereignis für den Wechsel in einen Wartezustand (Zustand steht schon)."""
    steuerung = sitzung.steuerung  # type: ignore[attr-defined]
    original = steuerung._melde

    def melde(art: str, text: str, **daten: object) -> None:
        if art == "durchgang_zustand" and daten.get("nach") in _WARTEND:
            time.sleep(dauer_s)
        original(art, text, **daten)

    monkeypatch.setattr(steuerung, "_melde", melde)


@pytest.mark.parametrize("verzoegerung_s", [0.0, 0.1])
def test_fehlerrueckruf_genau_einmal_bei_verzoegertem_ereignis(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verzoegerung_s: float
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    _langsam(sitzung, monkeypatch)
    _verzoegere_wartereignis(sitzung, monkeypatch, verzoegerung_s)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()
        aufrufe: list[str] = []

        def ueberspringen(anlass: Anlass) -> None:
            aufrufe.append(anlass.name)
            d.ueberspringe()

        bericht = d.warte(bei_fehler=ueberspringen, timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert aufrufe == ["M1"]
    assert dict(bericht.zusammenfassung) == {"fertig": 1, "fehler": 1, "uebersprungen": 1}
    assert not any("verworfen" in t for t in texte)


@pytest.mark.parametrize("verzoegerung_s", [0.0, 0.1])
def test_pausenpunktrueckruf_genau_einmal_bei_verzoegertem_ereignis(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verzoegerung_s: float
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    _langsam(sitzung, monkeypatch)
    _verzoegere_wartereignis(sitzung, monkeypatch, verzoegerung_s)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Umsetzen")
        s.messung("M2", set_datei(tmp_path))
        s.pausenpunkt("Zweiter")  # ein Duplikat würde ihn übergehen
        s.messung("M3", set_datei(tmp_path))
        d = s.starte_messung()
        aufrufe: list[str] = []

        def bestaetigen(anlass: Anlass) -> None:
            aufrufe.append(anlass.text)
            d.bestaetige()

        bericht = d.warte(bei_pausenpunkt=bestaetigen, timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig and len(bericht.messdateien) == 3
    assert aufrufe == ["Umsetzen", "Zweiter"]
    assert not any("verworfen" in t for t in texte)


def test_politik_wiederholen_sendet_bei_verzoegertem_ereignis_nur_einmal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    _langsam(sitzung, monkeypatch)
    _verzoegere_wartereignis(sitzung, monkeypatch, 0.1)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d = s.starte_messung(
            politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=1)
        )
        bericht = d.warte(timeout_s=30)  # zweites WIEDERHOLEN würde abbrechen (Obergrenze 1)
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig
    assert texte.count("Fehlerentscheidung: wiederholen") == 1
    assert not any("verworfen" in t for t in texte)


def test_politik_bestaetigen_sendet_bei_verzoegertem_ereignis_nur_einmal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung = _huelle(tmp_path)
    _langsam(sitzung, monkeypatch)
    _verzoegere_wartereignis(sitzung, monkeypatch, 0.1)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Erster")
        s.messung("M2", set_datei(tmp_path))
        s.pausenpunkt("Zweiter")
        s.messung("M3", set_datei(tmp_path))
        bericht = s.starte_messung(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN)).warte(
            timeout_s=30
        )
        texte = [e.text for e in huelle._ereignisse_log]
    assert bericht.vollstaendig and len(bericht.messdateien) == 3
    assert not any("verworfen" in t for t in texte)


@pytest.mark.parametrize("verzoegerung_s", [0.0, 0.1])
def test_zwei_aufeinanderfolgende_fehler_sind_zwei_wartezustaende(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verzoegerung_s: float
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0), StartFehler(vorgang=1)))
    _langsam(sitzung, monkeypatch)
    _verzoegere_wartereignis(sitzung, monkeypatch, verzoegerung_s)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        s.messung("M3", set_datei(tmp_path))
        d = s.starte_messung()
        aufrufe: list[str] = []

        def ueberspringen(anlass: Anlass) -> None:
            aufrufe.append(anlass.name)
            d.ueberspringe()

        bericht = d.warte(bei_fehler=ueberspringen, timeout_s=30)
        texte = [e.text for e in huelle._ereignisse_log]
    assert aufrufe == ["M1", "M2"]  # der zweite Fehler wird nicht vom ersten mitbeantwortet
    assert dict(bericht.zusammenfassung) == {"fertig": 1, "fehler": 2, "uebersprungen": 2}
    assert not any("verworfen" in t for t in texte)


@pytest.mark.parametrize("verzoegerung_s", [0.0, 0.1])
def test_wiederholung_derselben_messung_ist_ein_neuer_wartezustand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verzoegerung_s: float
) -> None:
    huelle, sitzung = _huelle(tmp_path, drehbuch=(StartFehler(vorgang=0), StartFehler(vorgang=1)))
    _langsam(sitzung, monkeypatch)
    _verzoegere_wartereignis(sitzung, monkeypatch, verzoegerung_s)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d: Durchgang = s.starte_messung()
        aufrufe: list[str] = []

        def antworten(anlass: Anlass) -> None:
            aufrufe.append(anlass.name)
            if len(aufrufe) == 1:
                d.wiederhole()  # derselbe Eintrag scheitert erneut: neuer Wartezustand
            else:
                d.ueberspringe()

        d.warte(bei_fehler=antworten, timeout_s=30, streng=False)
        texte = [e.text for e in huelle._ereignisse_log]
    assert aufrufe == ["M1", "M1"]
    assert texte.count("Fehlerentscheidung: wiederholen") == 1
    assert texte.count("Fehlerentscheidung: ueberspringen") == 1
    assert not any("verworfen" in t for t in texte)
