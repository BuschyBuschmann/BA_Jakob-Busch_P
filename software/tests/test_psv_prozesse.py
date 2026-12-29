"""PSV-Prozesserkennung (R-002, B3a): Zählung, Fehlerfall, tasklist-Auswertung, Konfiguration."""

from __future__ import annotations

import subprocess
import sys

import pytest

import ldv_automation.psv_prozesse as pp
from ldv_automation.konfig import STANDARD, KonfigFehler, pruefe_konfig
from ldv_automation.psv_prozesse import (
    STANDARD_PROZESSNAME,
    ProzessListeFehler,
    pruefe_psv_prozesse,
)

ART = {"art": "ldv-messrechner-konfig", "schema_version": 1}


def _liste(*eintraege: tuple[str, int]) -> pp.ProzessLeser:
    return lambda: list(eintraege)


ANDERE = [("explorer.exe", 4), ("python.exe", 77)]


def test_kein_prozess_milder_hinweis_mit_namen() -> None:
    """Zusatz auf Wunsch des Nutzers (R-002 definiert 0 nicht): Hinweis, kein Fehler."""
    stand = pruefe_psv_prozesse(_liste(*ANDERE), STANDARD_PROZESSNAME)
    assert stand.lesbar and stand.pids == () and stand.anzahl == 0
    text = stand.warntext()
    assert text is not None and "Kein Prozess „PSV.exe“ gefunden" in text
    assert "psv_prozessname" in text and "Der Start bleibt möglich." in text
    assert stand.protokoll() == {
        "prozessname": "PSV.exe",
        "pids": [],
        "lesbar": True,
        "grund": None,
    }


def test_tasklist_pfad_absolut_aus_systemroot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SYSTEMROOT", "D:\\WIN")
    assert pp.tasklist_pfad() == "D:\\WIN\\System32\\tasklist.exe"
    monkeypatch.delenv("SYSTEMROOT")
    assert pp.tasklist_pfad() == "C:\\Windows\\System32\\tasklist.exe"


def test_genau_ein_prozess_keine_warnung() -> None:
    stand = pruefe_psv_prozesse(_liste(*ANDERE, ("PSV.exe", 9992)), "PSV.exe")
    assert stand.pids == (9992,) and stand.warntext() is None


def test_zwei_prozesse_warnung_mit_beiden_pids_case_insensitiv() -> None:
    stand = pruefe_psv_prozesse(_liste(("psv.EXE", 8932), *ANDERE, ("PSV.exe", 1200)), "PSV.exe")
    assert stand.pids == (1200, 8932)
    text = stand.warntext()
    assert text is not None
    assert "Es laufen 2 PSV-Prozesse (PIDs 1200, 8932)." in text
    assert "Der Start bleibt möglich." in text
    assert stand.protokoll() == {
        "prozessname": "PSV.exe",
        "pids": [1200, 8932],
        "lesbar": True,
        "grund": None,
    }


def test_doppelte_pid_zaehlt_einmal() -> None:
    stand = pruefe_psv_prozesse(_liste(("PSV.exe", 5), ("PSV.exe", 5)), "PSV.exe")
    assert stand.pids == (5,) and stand.warntext() is None


def test_konfigurierter_name_wird_verwendet() -> None:
    stand = pruefe_psv_prozesse(_liste(("PSV.exe", 1), ("Andere.exe", 2)), "Andere.exe")
    assert stand.pids == (2,)


@pytest.mark.parametrize(
    "fehler", [ProzessListeFehler("nur Windows"), OSError("C:/Users/jakob/x"), ValueError("v")]
)
def test_fehler_der_abfrage_ist_nicht_lesbar_und_wirft_nicht(fehler: Exception) -> None:
    def leser() -> list[pp.ProzessEintrag]:
        raise fehler

    stand = pruefe_psv_prozesse(leser, "PSV.exe")
    assert not stand.lesbar and stand.pids == ()
    text = stand.warntext()
    assert text is not None and "nicht lesbar" in text and "Der Start bleibt möglich." in text
    assert "jakob" not in text and "Users" not in text  # nie Text fremder Ausnahmen übernehmen
    assert stand.protokoll()["lesbar"] is False and stand.protokoll()["pids"] == []


def test_tasklist_csv_wird_gelesen() -> None:
    text = (
        '"System Idle Process","0","Services","0","8 K"\r\n"PSV.exe","9992","Console","1","1 K"\r\n'
    )
    assert pp.parse_tasklist_csv('"a.exe","12","C","1","1 K"\n' + text) == [
        ("a.exe", 12),
        ("PSV.exe", 9992),
    ]  # PID 0 (Leerlauf) wird übersprungen


@pytest.mark.parametrize("text", ["", "INFO: keine Tasks\n", '"a.exe","x","C"\n'])
def test_tasklist_ausgabe_nicht_auswertbar_ist_fehler_nicht_null(text: str) -> None:
    with pytest.raises(ProzessListeFehler):
        pp.parse_tasklist_csv(text)


def test_echter_leser_ausserhalb_windows_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pp, "_ist_windows", lambda: False)
    with pytest.raises(ProzessListeFehler, match="nur unter Windows"):
        pp.lies_prozessliste()
    assert not pruefe_psv_prozesse(pp.lies_prozessliste, "PSV.exe").lesbar


def test_echter_leser_ruft_tasklist_lesend_ohne_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    aufrufe: list[tuple[object, dict[str, object]]] = []

    class Lauf:
        returncode = 0
        stdout = b'"PSV.exe","42","Console","1","1 K"\r\n'

    def fake_run(args: object, **kw: object) -> Lauf:
        aufrufe.append((args, kw))
        return Lauf()

    monkeypatch.setattr(pp, "_ist_windows", lambda: True)
    monkeypatch.setattr(subprocess, "run", fake_run)
    assert pp.lies_prozessliste() == [("PSV.exe", 42)]
    args, kw = aufrufe[0]
    assert args == [pp.tasklist_pfad(), "/FO", "CSV", "/NH"]
    assert "shell" not in kw and kw["timeout"] == pp.TASKLIST_TIMEOUT_S


@pytest.mark.parametrize("fehler", [subprocess.TimeoutExpired("tasklist", 5), FileNotFoundError()])
def test_echter_leser_zeitgrenze_und_fehlendes_programm(
    monkeypatch: pytest.MonkeyPatch, fehler: Exception
) -> None:
    def fake_run(*_a: object, **_k: object) -> None:
        raise fehler

    monkeypatch.setattr(pp, "_ist_windows", lambda: True)
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(ProzessListeFehler):
        pp.lies_prozessliste()


def test_echter_leser_rueckgabecode_ungleich_null(monkeypatch: pytest.MonkeyPatch) -> None:
    class Lauf:
        returncode = 1
        stdout = b""

    monkeypatch.setattr(pp, "_ist_windows", lambda: True)
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_k: Lauf())
    with pytest.raises(ProzessListeFehler, match="Code 1"):
        pp.lies_prozessliste()


# --- Konfiguration -----------------------------------------------------------------------


def test_konfig_standardname_ist_psv_exe() -> None:
    assert STANDARD.psv_prozessname == "PSV.exe"
    assert pruefe_konfig(dict(ART)).psv_prozessname == "PSV.exe"
    assert STANDARD.protokoll_info()["werte"]["psv_prozessname"] == "PSV.exe"  # type: ignore[index]


def test_konfig_prozessname_konfigurierbar() -> None:
    assert pruefe_konfig({**ART, "psv_prozessname": "PSV-Test.exe"}).psv_prozessname == (
        "PSV-Test.exe"
    )


@pytest.mark.parametrize(
    "wert", ["", "  ", " PSV.exe", 5, None, "C:\\Polytec\\PSV.exe", "a/b.exe", 'x".exe', "a" * 129]
)
def test_konfig_prozessname_ungueltig(wert: object) -> None:
    with pytest.raises(KonfigFehler, match=r"\$\.psv_prozessname"):
        pruefe_konfig({**ART, "psv_prozessname": wert})


# --- Job für den Hintergrundprozess der Oberfläche (#11) --------------------------------------


def test_job_ist_picklebar_und_liefert_das_ergebnis_der_synchronen_pruefung() -> None:
    import pickle

    leser = _liste(*ANDERE, ("PSV.exe", 1), ("PSV.exe", 2))
    assert pp.pruefe_psv_job(leser, "PSV.exe") == pruefe_psv_prozesse(leser, "PSV.exe")
    # Funktion, echter Leser und Ergebnis überqueren die Prozessgrenze (spawn: Pickle)
    funktion, echt = pickle.loads(pickle.dumps((pp.pruefe_psv_job, pp.lies_prozessliste)))
    stand = funktion(echt, "PSV.exe")
    assert pickle.loads(pickle.dumps(stand)) == stand


def test_job_im_echten_hintergrundprozess_nie_ein_wurf() -> None:
    import time

    from ldv_automation.hintergrund import ProzessAusfuehrer

    ausf = ProzessAusfuehrer()
    try:
        auftrag = ausf.starte(pp.pruefe_psv_job, pp.lies_prozessliste, "PSV.exe")
        ende = time.monotonic() + 20
        while not auftrag.fertig() and time.monotonic() < ende:
            time.sleep(0.01)
        stand = auftrag.ergebnis()
    finally:
        ausf.beende()
    if sys.platform == "win32":
        assert stand.lesbar in (True, False)
    else:
        assert not stand.lesbar and "nur unter Windows" in stand.grund
