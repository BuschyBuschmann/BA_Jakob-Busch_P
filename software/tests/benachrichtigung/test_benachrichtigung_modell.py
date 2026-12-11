"""Modell der Benachrichtigung (R-025): Nachricht, Bereinigung, Empfänger, Zustellung."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from benachrichtigung_hilfen import ADRESSE_DANIEL

from ldv_automation.benachrichtigung import (
    Anlass,
    Empfaenger,
    Nachricht,
    ZustellStatus,
    Zustellung,
)
from ldv_automation.benachrichtigung.modell import (
    KURZTEXTE,
    NAME_MAX_ZEICHEN,
    bereinige_ausnahmetext,
    bereinige_name,
)

JETZT = datetime(2026, 12, 10, 14, 3, 22, tzinfo=timezone(timedelta(hours=1)))


def _nachricht(**kw: object) -> Nachricht:
    args: dict[str, object] = {
        "anlass": Anlass.MESSUNG_FERTIG,
        "messungsname": "Platte_Mitte",
        "durchgang": "Nachtlauf",
        "zeitpunkt": JETZT,
    }
    args.update(kw)
    return Nachricht(**args)  # type: ignore[arg-type]


def test_jeder_anlass_hat_einen_festen_kurztext() -> None:
    assert set(KURZTEXTE) == set(Anlass)
    assert all(t and "\n" not in t for t in KURZTEXTE.values())


def test_text_enthaelt_ereignis_messung_durchgang_und_uhrzeit() -> None:
    n = _nachricht()
    assert n.betreff == "LDV: Messung fertig - Platte_Mitte"
    assert n.text == (
        "Ereignis: Messung fertig\n"
        "Messung: Platte_Mitte\n"
        "Durchgang: Nachtlauf\n"
        "Uhrzeit: 2026-12-10 14:03:22 +0100\n"
    )


def test_ohne_messungsname_und_durchgang_fehlen_die_zeilen() -> None:
    n = _nachricht(anlass=Anlass.TEST, messungsname=None, durchgang="")
    assert n.betreff == "LDV: Testnachricht"
    assert n.text == "Ereignis: Testnachricht\nUhrzeit: 2026-12-10 14:03:22 +0100\n"


def test_zeitpunkt_ohne_zone_wird_abgelehnt() -> None:
    with pytest.raises(ValueError, match="zeitzonenbehaftet"):
        _nachricht(zeitpunkt=datetime(2026, 12, 10, 14, 0, 0))


@pytest.mark.parametrize(
    ("roh", "erwartet"),
    [
        ("M1\r\nBcc: boese@example.invalid", "M1 Bcc: boese@example.invalid"),
        ("a\nb\rc\td", "a b c d"),
        (f"x\x00y\x1bz{chr(0x202E)}q{chr(0x2028)}w{chr(0x2029)}v", "x y z q w v"),
        ("  viel   Raum  ", "viel Raum"),
        ("Plätte-Ä_1", "Plätte-Ä_1"),
    ],
)
def test_namen_werden_von_steuerzeichen_und_zeilenumbruechen_befreit(
    roh: str, erwartet: str
) -> None:
    assert bereinige_name(roh) == erwartet
    n = _nachricht(messungsname=roh, durchgang=roh)
    assert n.messungsname == erwartet and n.durchgang == erwartet
    for zeile in (n.betreff, n.text):
        assert "\r" not in zeile
    assert "\n" not in n.betreff and n.text.count("\n") == 4


def test_namen_werden_auf_200_zeichen_gekuerzt() -> None:
    n = _nachricht(messungsname="x" * 1000, durchgang="y" * 1000)
    assert n.messungsname == "x" * NAME_MAX_ZEICHEN and n.durchgang == "y" * NAME_MAX_ZEICHEN
    assert len(n.betreff) < 300


def test_ausnahmetext_maskiert_adressen_urls_token_und_geheimnisse() -> None:
    token = "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
    roh = (
        f"Fehler an {ADRESSE_DANIEL}: https://webex.example.invalid/hooks/abc?x=1 "
        f"und www.example.invalid/pfad Bearer {token} intern=Daniel.Beispiel\r\nzweite Zeile"
    )
    text = bereinige_ausnahmetext(roh, ("Daniel.Beispiel",))
    for geheim in (ADRESSE_DANIEL, "webex.example", "www.", token, "Daniel.Beispiel", "\n", "\r"):
        assert geheim not in text
    assert "<url>" in text and "<geheim>" in text and "<maskiert>" in text


def test_ausnahmetext_wird_gekuerzt_und_geheimnis_ohne_beachtung_der_grossschreibung() -> None:
    text = bereinige_ausnahmetext("GEHEIM " + "z " * 500, ("geheim",))
    assert "GEHEIM" not in text and len(text) <= 200


def test_empfaenger_repr_und_str_zeigen_keine_adresse() -> None:
    e = Empfaenger("Daniel", {"outlook": ADRESSE_DANIEL})
    for text in (repr(e), str(e), f"{e!r}", repr([e])):
        assert ADRESSE_DANIEL not in text and "example" not in text
    assert "Daniel" in repr(e) and "outlook" in repr(e)
    assert e.kennungen["outlook"] == ADRESSE_DANIEL
    assert hash(e) == hash(Empfaenger("Daniel", {}))


def test_empfaenger_kennungen_sind_schreibgeschuetzt() -> None:
    quelle = {"outlook": ADRESSE_DANIEL}
    e = Empfaenger("Daniel", quelle)
    quelle["outlook"] = "anders@example.invalid"
    assert e.kennungen["outlook"] == ADRESSE_DANIEL
    with pytest.raises(TypeError):
        e.kennungen["x"] = "y"  # type: ignore[index]


@pytest.mark.parametrize(
    ("status", "teil"),
    [
        (ZustellStatus.UEBERGEBEN, "übergeben"),
        (ZustellStatus.FEHLER, "fehlgeschlagen"),
        (ZustellStatus.ZEITLIMIT, "Frist"),
        (ZustellStatus.VERWORFEN, "verworfen"),
    ],
)
def test_zustellung_text_sagt_uebergeben_nie_zugestellt(status: ZustellStatus, teil: str) -> None:
    z = Zustellung(
        nummer=3,
        anlass=Anlass.PAUSENPUNKT,
        kanal="outlook",
        empfaenger="Daniel",
        status=status,
        zeitpunkt=JETZT,
        dauer_s=0.123456,
        detail="Grund",
    )
    assert teil in z.text() and "zugestellt" not in z.text() and "(Grund)" in z.text()
    d = z.als_dict()
    assert d["status"] == status.value and d["dauer_s"] == 0.123
    assert d["empfaenger"] == "Daniel" and "adresse" not in str(d)
