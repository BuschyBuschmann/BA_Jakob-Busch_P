"""Outlook-Kanal (R-025) mit Ersatzmodulen für pywin32 (läuft unter Linux).

Die echte COM-Schnittstelle ist nur am Messrechner prüfbar (Gerätetest C8, unbestätigt).
"""

from __future__ import annotations

import sys
import types
from datetime import datetime, timedelta, timezone

import pytest
from benachrichtigung_hilfen import ADRESSE_DANIEL

from ldv_automation.benachrichtigung import Anlass, Empfaenger, Nachricht, ZustellFehler
from ldv_automation.benachrichtigung.outlook import PROGID, OutlookKanal

JETZT = datetime(2026, 12, 10, 14, 3, 22, tzinfo=timezone(timedelta(hours=1)))
NACHRICHT = Nachricht(
    anlass=Anlass.MESSUNG_FERTIG, messungsname="M1", durchgang="Nacht", zeitpunkt=JETZT
)
DANIEL = Empfaenger("Daniel", {"outlook": ADRESSE_DANIEL})


class _Mail:
    def __init__(self, protokoll: list[str], send_fehler: Exception | None) -> None:
        self._p = protokoll
        self._fehler = send_fehler
        self.To = ""
        self.Subject = ""
        self.Body = ""

    def Send(self) -> None:  # noqa: N802  (COM-Name)
        self._p.append(f"Send(To={self.To!r}, Subject={self.Subject!r}, Body={self.Body!r})")
        if self._fehler is not None:
            raise self._fehler


class _App:
    def __init__(self, protokoll: list[str], send_fehler: Exception | None) -> None:
        self._p = protokoll
        self._fehler = send_fehler

    def CreateItem(self, art: int) -> _Mail:  # noqa: N802  (COM-Name)
        self._p.append(f"CreateItem({art})")
        return _Mail(self._p, self._fehler)


def _installiere(
    monkeypatch: pytest.MonkeyPatch,
    *,
    send_fehler: Exception | None = None,
    dispatch_fehler: Exception | None = None,
) -> list[str]:
    protokoll: list[str] = []

    def dispatch(progid: str) -> _App:
        protokoll.append(f"Dispatch({progid!r})")
        if dispatch_fehler is not None:
            raise dispatch_fehler
        return _App(protokoll, send_fehler)

    pythoncom = types.ModuleType("pythoncom")
    pythoncom.CoInitialize = lambda: protokoll.append("CoInitialize")  # type: ignore[attr-defined]
    pythoncom.CoUninitialize = lambda: protokoll.append("CoUninitialize")  # type: ignore[attr-defined]
    client = types.ModuleType("win32com.client")
    client.dynamic = types.SimpleNamespace(Dispatch=dispatch)  # type: ignore[attr-defined]
    win32com = types.ModuleType("win32com")
    win32com.client = client  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pythoncom", pythoncom)
    monkeypatch.setitem(sys.modules, "win32com", win32com)
    monkeypatch.setitem(sys.modules, "win32com.client", client)
    return protokoll


def test_outlook_erzeugt_eine_mail_und_sendet_sie_mit_com_init_und_freigabe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    protokoll = _installiere(monkeypatch)
    OutlookKanal().sende(NACHRICHT, DANIEL)
    assert protokoll == [
        "CoInitialize",
        f"Dispatch({PROGID!r})",
        "CreateItem(0)",
        f"Send(To={ADRESSE_DANIEL!r}, Subject={NACHRICHT.betreff!r}, Body={NACHRICHT.text!r})",
        "CoUninitialize",
    ]
    assert OutlookKanal().name == "outlook" and PROGID == "Outlook.Application"


def test_outlook_ohne_adresse_wirft_zustellfehler_ohne_com() -> None:
    with pytest.raises(ZustellFehler, match="keine Outlook-Adresse"):
        OutlookKanal().sende(NACHRICHT, Empfaenger("Daniel", {"webex": "x"}))
    with pytest.raises(ZustellFehler, match="keine Outlook-Adresse"):
        OutlookKanal().sende(NACHRICHT, Empfaenger("Daniel", {"outlook": ""}))


def test_outlook_ohne_pywin32_meldet_einen_zustellfehler(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "pythoncom", None)  # Import schlägt mit ImportError fehl
    with pytest.raises(ZustellFehler, match="pywin32 nicht verfügbar"):
        OutlookKanal().sende(NACHRICHT, DANIEL)


@pytest.mark.parametrize("wo", ["send", "dispatch"])
def test_outlook_fehler_werden_bereinigt_und_com_wird_freigegeben(
    monkeypatch: pytest.MonkeyPatch, wo: str
) -> None:
    fehler = RuntimeError(f"(-2147467259, 'Fehler', '{ADRESSE_DANIEL}', http://x.invalid/h)")
    protokoll = _installiere(
        monkeypatch,
        send_fehler=fehler if wo == "send" else None,
        dispatch_fehler=fehler if wo == "dispatch" else None,
    )
    with pytest.raises(ZustellFehler) as ausnahme:
        OutlookKanal().sende(NACHRICHT, DANIEL)
    text = str(ausnahme.value)
    assert text.startswith("Outlook: RuntimeError:")
    assert ADRESSE_DANIEL not in text and "x.invalid" not in text
    assert protokoll[0] == "CoInitialize" and protokoll[-1] == "CoUninitialize"
