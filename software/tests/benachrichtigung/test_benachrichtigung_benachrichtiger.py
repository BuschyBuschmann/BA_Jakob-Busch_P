"""Benachrichtiger (R-025): Zustellung, Nicht-Blockieren, Frist, Überlauf, Erholung, Flush."""

from __future__ import annotations

import threading
import time
from datetime import datetime

import pytest
from benachrichtigung_hilfen import ADRESSE_DANIEL, ADRESSE_FLORIAN, buch

from ldv_automation.benachrichtigung import (
    Anlass,
    AttrappenModus,
    Benachrichtiger,
    MailAttrappe,
    ZustellFehler,
    ZustellStatus,
    Zustellung,
)
from ldv_automation.benachrichtigung.modell import Empfaenger, Nachricht

MELDE_GRENZE_S = 0.05
"""Plan A6: ``melde()`` darf höchstens 50 ms dauern, auch bei hängendem Kanal."""


def _status(zustellungen: tuple[Zustellung, ...]) -> list[tuple[str, str, ZustellStatus]]:
    return [(z.kanal, z.empfaenger, z.status) for z in zustellungen]


def _melde_zeit(b: Benachrichtiger) -> float:
    t0 = time.perf_counter()
    b.melde(Anlass.MESSUNG_FERTIG, "M1", "Nacht")
    return time.perf_counter() - t0


class _Wirft:
    """Kanal, der eine fremde Ausnahme mit Adresse im Text wirft."""

    name = "outlook"

    def sende(self, nachricht: Nachricht, empfaenger: Empfaenger) -> None:
        raise RuntimeError(f"com_error bei {empfaenger.kennungen['outlook']} https://x.invalid/t")


def test_nachricht_geht_an_alle_gewaehlten_empfaenger_und_ruft_den_rueckruf() -> None:
    kanal = MailAttrappe("outlook")
    erhalten: list[Zustellung] = []
    b = Benachrichtiger([kanal], buch(), frist_s=5, rueckruf=erhalten.append)
    assert b.empfaenger_namen == ("Daniel", "Florian")
    nummer = b.melde(Anlass.MESSUNG_FERTIG, "Platte", "Nacht")
    assert nummer == 1 and b.warte_leer(5)
    assert [(g.empfaenger, g.kennung) for g in kanal.gesendet] == [
        ("Daniel", ADRESSE_DANIEL),
        ("Florian", ADRESSE_FLORIAN),
    ]
    assert kanal.gesendet[0].nachricht.messungsname == "Platte"
    z = b.zustellungen()
    assert _status(z) == [
        ("outlook", "Daniel", ZustellStatus.UEBERGEBEN),
        ("outlook", "Florian", ZustellStatus.UEBERGEBEN),
    ]
    assert erhalten == list(z) and all(x.nummer == 1 for x in z)
    assert b.ueberlauf == 0 and b.interne_fehler == 0 and b.haengende_kanaele == ()


def test_versand_laeuft_nicht_im_aufrufenden_thread() -> None:
    namen: list[str] = []

    class _Merkt(MailAttrappe):
        def sende(self, nachricht: Nachricht, empfaenger: Empfaenger) -> None:
            namen.append(threading.current_thread().name)
            super().sende(nachricht, empfaenger)

    b = Benachrichtiger([_Merkt("outlook")], buch(), frist_s=5)
    b.melde(Anlass.TEST)
    assert b.warte_leer(5)
    assert namen and all(n != threading.current_thread().name for n in namen)
    assert all(n.startswith("ldv-versand-") for n in namen)


def test_ohne_empfaenger_oder_nach_dem_schliessen_wird_nichts_eingereiht() -> None:
    kanal = MailAttrappe("outlook")
    b = Benachrichtiger([kanal], buch(), frist_s=5)
    b.waehle_keine()
    assert b.melde(Anlass.TEST) is None
    b.waehle("Anna")
    assert b.melde(Anlass.TEST) == 1 and b.warte_leer(5)
    assert [g.empfaenger for g in kanal.gesendet] == ["Anna"]
    assert b.schliesse(1) == 0
    assert b.melde(Anlass.TEST) is None and len(kanal.gesendet) == 1


def test_empfaengerwahl_unbekannter_name_laesst_die_wahl_unveraendert() -> None:
    b = Benachrichtiger([MailAttrappe("outlook")], buch(), frist_s=5)
    b.waehle("Anna")
    with pytest.raises(ValueError, match="Unbekannter Empfänger"):
        b.waehle("Anna", "Niemand")
    assert list(b.empfaenger_namen) == ["Anna"]
    b.waehle_standard()
    assert list(b.empfaenger_namen) == ["Daniel", "Florian"]


def test_protokoll_info_enthaelt_nur_kanaele_namen_und_sha() -> None:
    b = Benachrichtiger([MailAttrappe("outlook")], buch(), frist_s=7)
    b.waehle("Anna")
    info = b.protokoll_info()
    assert info == {
        "kanaele": ["outlook"],
        "empfaenger": ["Anna"],
        "adressbuch_sha256": "ab" * 32,
        "frist_s": 7.0,
    }
    assert "example.invalid" not in repr(info) and "example.invalid" not in repr(b.adressbuch)


def test_haengender_kanal_blockiert_melde_nie_und_der_zweite_kanal_liefert() -> None:
    haengt = MailAttrappe("outlook", modus=AttrappenModus.HAENGT)
    gut = MailAttrappe("webex")
    b = Benachrichtiger([haengt, gut], buch("outlook", "webex"), frist_s=0.2)
    zeiten = [_melde_zeit(b) for _ in range(5)]
    assert max(zeiten) < MELDE_GRENZE_S, zeiten
    assert b.warte_leer(10)
    assert len(gut.gesendet) == 10  # 5 Nachrichten x 2 Empfänger: der zweite Kanal ist unberührt
    z = [x for x in b.zustellungen() if x.kanal == "outlook"]
    assert z[0].status is ZustellStatus.ZEITLIMIT and "0.2 s" in z[0].detail
    assert z[0].dauer_s >= 0.2 and "hängend" in z[0].detail
    assert {x.status for x in z[1:]} == {ZustellStatus.VERWORFEN}
    assert haengt.aufrufe == 1 and b.haengende_kanaele == ("outlook",)
    haengt.gib_frei()


def test_kanal_erholt_sich_nach_rueckkehr_des_haengenden_aufrufs() -> None:
    kanal = MailAttrappe("outlook", modus=AttrappenModus.HAENGT)
    b = Benachrichtiger([kanal], buch(), frist_s=0.2)
    b.melde(Anlass.TEST)
    b.melde(Anlass.TEST)
    assert b.warte_leer(10)
    assert b.haengende_kanaele == ("outlook",)
    kanal.gib_frei()  # der hängende Aufruf kehrt zurück
    for _ in range(100):
        if not b.haengende_kanaele:
            break
        time.sleep(0.02)
    assert not b.haengende_kanaele
    b.melde(Anlass.TEST)
    assert b.warte_leer(10)
    letzte = b.zustellungen()[-2:]
    assert [z.status for z in letzte] == [ZustellStatus.UEBERGEBEN] * 2


def test_frist_ueberschreitung_ergibt_zeitlimit_und_die_kennung_bleibt_aus_dem_detail() -> None:
    kanal = MailAttrappe("outlook", modus=AttrappenModus.LANGSAM, verzoegerung_s=1.0)
    b = Benachrichtiger([kanal], buch(), frist_s=0.2)
    b.waehle("Daniel")
    b.melde(Anlass.MESSUNG_FERTIG, "M")
    assert b.warte_leer(10)
    (z,) = b.zustellungen()
    assert z.status is ZustellStatus.ZEITLIMIT and 0.2 <= z.dauer_s < 0.8
    assert ADRESSE_DANIEL not in z.text()


def test_queue_ueberlauf_verwirft_zaehlt_und_blockiert_nie() -> None:
    kanal = MailAttrappe("outlook", modus=AttrappenModus.HAENGT)
    b = Benachrichtiger([kanal], buch(), frist_s=30, queue_groesse=3)
    b.waehle("Daniel")
    b.melde(Anlass.TEST)
    assert kanal.aufruf_beginn.wait(5)  # Worker hat die erste Nachricht und hängt darin
    zeiten = [_melde_zeit(b) for _ in range(9)]  # 3 passen in die Queue, 6 laufen über
    assert max(zeiten) < MELDE_GRENZE_S, zeiten
    assert b.ueberlauf == 6
    verworfen = [z for z in b.zustellungen() if z.detail == "Warteschlange voll"]
    assert len(verworfen) == 6 and all(z.status is ZustellStatus.VERWORFEN for z in verworfen)
    kanal.gib_frei()
    assert b.warte_leer(10)
    assert len(kanal.gesendet) == 4  # die erste und die drei eingereihten


def test_kanalfehler_wird_zum_ergebnis_mit_maskiertem_text() -> None:
    b = Benachrichtiger([_Wirft()], buch(), frist_s=5)
    b.waehle("Daniel")
    b.melde(Anlass.TEST)
    assert b.warte_leer(5)
    (z,) = b.zustellungen()
    assert z.status is ZustellStatus.FEHLER and z.detail.startswith("RuntimeError: ")
    for geheim in (ADRESSE_DANIEL, "x.invalid", "https"):
        assert geheim not in z.detail and geheim not in z.text()


def test_zustellfehler_der_attrappe_wird_zum_ergebnis_mit_maskierter_adresse() -> None:
    kanal = MailAttrappe(
        "outlook", modus=AttrappenModus.FEHLER, fehlertext=f"abgelehnt: {ADRESSE_FLORIAN}"
    )
    b = Benachrichtiger([kanal], buch(), frist_s=5)
    b.waehle("Florian")
    b.melde(Anlass.TEST)
    assert b.warte_leer(5)
    (z,) = b.zustellungen()
    assert z.status is ZustellStatus.FEHLER and z.detail == "abgelehnt: <maskiert>"


def test_fehlende_kennung_fuer_den_kanal_ist_ein_fehler_kein_absturz() -> None:
    b = Benachrichtiger([MailAttrappe("webex")], buch("outlook"), frist_s=5)
    b.melde(Anlass.TEST)
    assert b.warte_leer(5)
    assert {z.status for z in b.zustellungen()} == {ZustellStatus.FEHLER}
    assert "keine Kennung" in b.zustellungen()[0].detail


def test_melde_faengt_jede_ausnahme_und_zaehlt_sie() -> None:
    class _KaputteUhr:
        def jetzt(self) -> datetime:
            raise RuntimeError("Uhr defekt")

    b = Benachrichtiger([MailAttrappe("outlook")], buch(), frist_s=5, uhr=_KaputteUhr())
    assert b.melde(Anlass.TEST) is None
    assert b.interne_fehler == 1


def test_ausnahme_im_rueckruf_stoppt_den_worker_nicht() -> None:
    def kaputt(_z: Zustellung) -> None:
        raise RuntimeError("Rückruf defekt")

    kanal = MailAttrappe("outlook")
    b = Benachrichtiger([kanal], buch(), frist_s=5, rueckruf=kaputt)
    b.melde(Anlass.TEST)
    b.melde(Anlass.TEST)
    assert b.warte_leer(5)
    assert len(kanal.gesendet) == 4 and b.interne_fehler == 4


def test_schliesse_wartet_auf_ausstehende_nachrichten_hoechstens_die_frist() -> None:
    kanal = MailAttrappe("outlook", modus=AttrappenModus.LANGSAM, verzoegerung_s=0.1)
    b = Benachrichtiger([kanal], buch(), frist_s=3)
    b.waehle("Daniel")
    for _ in range(3):
        b.melde(Anlass.MESSUNG_FERTIG, "M")
    t0 = time.perf_counter()
    assert b.schliesse() == 0  # alles bearbeitet, bevor die Frist abläuft
    assert time.perf_counter() - t0 < 3
    assert len(kanal.gesendet) == 3


def test_schliesse_ueberschreitet_die_frist_nicht_und_verwirft_den_rest() -> None:
    kanal = MailAttrappe("outlook", modus=AttrappenModus.HAENGT)
    b = Benachrichtiger([kanal], buch(), frist_s=30)
    b.waehle("Daniel")
    for _ in range(4):
        b.melde(Anlass.MESSUNG_FERTIG, "M")
    assert kanal.aufruf_beginn.wait(5)
    t0 = time.perf_counter()
    rest = b.schliesse(0.3)
    dauer = time.perf_counter() - t0
    assert dauer < 1.0, dauer  # Frist 0,3 s plus Auslaufzeit, nie die 30 s der Zustellung
    assert rest == 0  # der Rest wurde als VERWORFEN abgearbeitet
    details = [z.detail for z in b.zustellungen()]
    assert "bei Sitzungsende nicht abgewartet" in details and "Sitzung beendet" in details
    assert b.schliesse(0.1) == 0  # mehrfaches Schließen ist unschädlich
    kanal.gib_frei()


def test_schliesse_ohne_nachrichten_kehrt_sofort_zurueck() -> None:
    b = Benachrichtiger([MailAttrappe("outlook")], buch(), frist_s=30)
    t0 = time.perf_counter()
    assert b.schliesse() == 0
    assert time.perf_counter() - t0 < 0.5


@pytest.mark.parametrize(
    ("kwargs", "teil"),
    [
        ({"kanaele": []}, "mindestens ein Kanal"),
        ({"kanaele": ["a", "a"]}, "nicht eindeutig"),
        ({"frist_s": 0}, "frist_s"),
        ({"frist_s": -1}, "frist_s"),
        ({"frist_s": float("inf")}, "frist_s"),
        ({"frist_s": float("nan")}, "frist_s"),
        ({"frist_s": True}, "frist_s"),
        ({"queue_groesse": 0}, "queue_groesse"),
    ],
)
def test_ungueltige_einstellungen_werden_abgelehnt(kwargs: dict[str, object], teil: str) -> None:
    args: dict[str, object] = {"kanaele": ["outlook"], "frist_s": 5.0}
    args.update(kwargs)
    kanaele = [MailAttrappe(str(n)) for n in args.pop("kanaele")]  # type: ignore[attr-defined]
    with pytest.raises(ValueError, match=teil):
        Benachrichtiger(kanaele, buch(), **args)  # type: ignore[arg-type]


def test_zustellfehler_ist_eine_ausnahme_mit_text() -> None:
    assert str(ZustellFehler("x")) == "x"
