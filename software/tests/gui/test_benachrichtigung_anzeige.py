"""A6-2: Qt-freie Anzeigelogik der Benachrichtigung (Chip, Wortlaut, Band, Quittierung)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from gui_hilfen import Z, bild

from ldv_automation.gui import anzeige as a
from ldv_automation.gui import tokens as t
from ldv_automation.sitzung import (
    Anlass,
    BenachrichtigungsBild,
    Betriebsart,
    KanalBild,
    ZustellStatus,
    Zustellung,
)

ADRESSE = "daniel.beispiel@example.invalid"


def zust(
    nummer: int,
    status: ZustellStatus = ZustellStatus.UEBERGEBEN,
    empfaenger: str = "A. Beispiel",
    anlass: Anlass = Anlass.MESSUNG_FERTIG,
    detail: str = "",
    minute: int = 10,
    kanal: str = "outlook",
) -> Zustellung:
    return Zustellung(
        nummer=nummer,
        anlass=anlass,
        kanal=kanal,
        empfaenger=empfaenger,
        status=status,
        zeitpunkt=datetime(2026, 12, 11, 14, minute, 5, tzinfo=UTC),
        detail=detail,
    )


def ben(**felder: object) -> BenachrichtigungsBild:
    werte: dict[str, object] = {
        "aktiv": True,
        "namen": ("A. Beispiel", "B. Beispiel", "C. Beispiel"),
        "gewaehlt": ("A. Beispiel", "B. Beispiel"),
        "standard": ("A. Beispiel", "B. Beispiel"),
        "kanaele": (KanalBild("outlook", False, None),),
        "zustellungen": (),
        "frist_s": 5.0,
        "speicherbar": True,
    }
    werte.update(felder)
    return BenachrichtigungsBild(**werte)  # type: ignore[arg-type]


def test_ui_2_chip_zustaende_mit_symbol_und_wort() -> None:
    brief = t.symbol("brief")
    bereit = a.chip_anzeige(ben())
    assert (bereit.zustand, bereit.text) == ("bereit", f"{brief} Outlook {t.symbol('fertig')}")
    assert "A. Beispiel, B. Beispiel" in bereit.voll
    fehl = ben(
        zustellungen=(zust(1, ZustellStatus.FEHLER, detail="RPC"),),
        kanaele=(KanalBild("outlook", False, zust(1, ZustellStatus.FEHLER)),),
    )
    c = a.chip_anzeige(fehl)
    assert (c.zustand, c.text) == ("fehler", f"{brief} Outlook {t.symbol('warnung')}")
    assert "fehlgeschlagen" in c.voll
    c = a.chip_anzeige(ben(kanaele=(KanalBild("outlook", True, None),)))
    assert (c.zustand, c.text) == ("haengt", f"{brief} Outlook {t.symbol('sanduhr')}")
    assert "hängt" in c.voll
    c = a.chip_anzeige(ben(gewaehlt=()))
    assert (c.zustand, c.text) == ("keine_empfaenger", f"{brief} keine Benachrichtigung")
    c = a.chip_anzeige(ben(aktiv=False, kanaele=()))
    assert (c.zustand, c.text) == ("aus", f"{brief} aus")
    for leer in (None, ben(aktiv=False, adressbuch_fehler="Adressbuch nicht lesbar: x.json")):
        c = a.chip_anzeige(leer)
        assert (c.zustand, c.text) == ("nicht_eingerichtet", f"{brief} nicht eingerichtet")
        assert c.kompakt == f"{brief} –"
        assert "nicht eingerichtet" in c.voll


def test_ui_3_kompakter_chip_hat_nur_symbole_und_der_volltext_bleibt() -> None:
    for b in (
        ben(),
        ben(gewaehlt=()),
        ben(aktiv=False),
        ben(kanaele=(KanalBild("outlook", True, None),)),
    ):
        c = a.chip_anzeige(b)
        assert len(c.kompakt) <= 3 and c.kompakt.startswith(t.symbol("brief"))
        assert len(c.voll) > len(c.kompakt)
    assert a.CHIP_KOMPAKT_MAX_BREITE_PX == 1100


def test_chip_zeigt_webex_nur_wenn_ein_echter_kanal_existiert() -> None:
    assert "Webex" not in a.chip_anzeige(ben()).text
    zwei = ben(kanaele=(KanalBild("outlook", False, None), KanalBild("webex", False, None)))
    assert "Outlook/Webex" in a.chip_anzeige(zwei).text


def test_ui_7_wortlaut_der_ergebnisse() -> None:
    assert a.zustell_ergebnis_text(zust(1)) == "an Outlook übergeben"
    assert a.zustell_ergebnis_text(zust(1, ZustellStatus.FEHLER, detail="COM-Fehler")) == (
        "nicht übergeben: COM-Fehler"
    )
    assert a.zustell_ergebnis_text(zust(1, ZustellStatus.ZEITLIMIT, detail="keine Antwort")) == (
        "nicht übergeben: Zeitlimit"
    )
    assert a.zustell_ergebnis_text(
        zust(1, ZustellStatus.VERWORFEN, detail="Warteschlange voll")
    ) == ("verworfen")
    assert a.zustell_ergebnis_text(zust(1, ZustellStatus.FEHLER)) == "nicht übergeben: Fehler"
    alle = " ".join(
        a.zustell_ergebnis_text(zust(1, s, detail="x")) + a.BEN_UEBERGEBEN_HINWEIS
        for s in ZustellStatus
    )
    for verboten in ("zugestellt", "gesendet", "angekommen"):
        assert verboten not in alle.lower()


def test_ui_4_adressen_werden_auch_im_detail_maskiert() -> None:
    text = a.zustell_ergebnis_text(zust(1, ZustellStatus.FEHLER, detail=f"Fehler bei {ADRESSE}!"))
    assert ADRESSE not in text and "@" not in text and "<adresse>" in text
    assert "@" not in a.ohne_adresse(f"a {ADRESSE} b")


def test_ui_7_liste_hoechstens_20_neueste_oben() -> None:
    z = tuple(zust(i, minute=i % 60) for i in range(1, 31))
    liste = a.letzte_zustellungen(z)
    assert len(liste) == 20 and liste[0].nummer == 30 and liste[-1].nummer == 11
    assert a.letzte_zustellungen(z[:3])[0].nummer == 3 and a.letzte_zustellungen(()) == ()
    zeile = a.zustell_zeile(zust(1, anlass=Anlass.TEST))
    assert zeile == ("14:10:05", "Outlook", "A. Beispiel", "Test", "an Outlook übergeben")


def test_standard_abweichung_ignoriert_die_reihenfolge() -> None:
    assert not a.standard_abweicht(ben())
    assert not a.standard_abweicht(ben(gewaehlt=("B. Beispiel", "A. Beispiel")))
    assert a.standard_abweicht(ben(gewaehlt=("A. Beispiel",)))
    assert a.standard_abweicht(ben(gewaehlt=()))


def test_ui_11_startzeile() -> None:
    assert (
        a.start_benachrichtigung_text(ben())
        == "Benachrichtigung: A. Beispiel, B. Beispiel (Outlook)"
    )
    assert a.start_benachrichtigung_text(ben(gewaehlt=())) == (
        "Benachrichtigung: keine Empfänger gewählt"
    )
    assert a.start_benachrichtigung_text(ben(aktiv=False)) == "Benachrichtigung: aus"
    assert a.start_benachrichtigung_text(None) == "Benachrichtigung: aus"
    assert a.start_benachrichtigung_text(ben(aktiv=False, adressbuch_fehler="x")) == (
        "Benachrichtigung: nicht eingerichtet"
    )


def test_ui_12_band_einzeln_mehrere_und_stil() -> None:
    fehler = (zust(3, ZustellStatus.FEHLER, detail="x", minute=10),)
    h = a.hinweis(bild(), benachrichtigung=a.BenachrichtigungsLage(zustellfehler=fehler))
    assert h is not None and h.fall == "11" and h.stil == "warn" and not h.alarm
    assert h.text == (
        f"{t.symbol('warnung')} Benachrichtigung an Outlook nicht übergeben "
        "(A. Beispiel, 14:10). Die Messung läuft weiter."
    )
    assert [k.schluessel for k in h.knoepfe] == ["details", "verstanden"]
    assert [k.text for k in h.knoepfe] == ["Details", "Verstanden"]
    mehr = (*fehler, zust(4, ZustellStatus.ZEITLIMIT, empfaenger="B. Beispiel"))
    h2 = a.hinweis(bild(), benachrichtigung=a.BenachrichtigungsLage(zustellfehler=mehr))
    assert h2 is not None and "2 Benachrichtigungen nicht übergeben" in h2.text
    assert a.hinweis(bild(), benachrichtigung=a.BenachrichtigungsLage()) == a.hinweis(bild())


@pytest.mark.parametrize(
    ("zustand", "fall"),
    [
        (Z.WARTET_AUF_ENTSCHEIDUNG, "4"),
        (Z.WARTET_AUF_BESTAETIGUNG, "5"),
        (Z.GERAET_UNKLAR, "1"),
        (Z.ABBRUCH_LAEUFT, "2"),
    ],
)
def test_ui_12_messfehlerhinweise_haben_vorrang(zustand: object, fall: str) -> None:
    lage = a.BenachrichtigungsLage(zustellfehler=(zust(1, ZustellStatus.FEHLER),))
    h = a.hinweis(bild(durchgang=zustand), benachrichtigung=lage)
    assert h is not None and h.fall == fall


def test_ui_12_zustellfehler_stehen_hinter_pause_ende_und_abgleich() -> None:
    lage = a.BenachrichtigungsLage(zustellfehler=(zust(1, ZustellStatus.FEHLER),))
    for z, fall in ((Z.PAUSIERT, "6b"), (Z.PAUSE_ANGEFORDERT, "6a")):
        h = a.hinweis(bild(durchgang=z), benachrichtigung=lage)
        assert h is not None and h.fall == fall, z
    pausiert = a.hinweis(bild(durchgang=Z.PAUSIERT), benachrichtigung=lage)
    assert pausiert is not None and [k.schluessel for k in pausiert.knoepfe] == ["fortsetzen"]
    beendet = a.hinweis(
        bild(durchgang=Z.BEENDET, durchgangsordner="/tmp/x", zuruecksetzen_moeglich=True),
        benachrichtigung=lage,
    )
    assert beendet is not None and beendet.fall == "7"
    assert [k.schluessel for k in beendet.knoepfe] == ["zuruecksetzen", "ordner", "schliessen"]
    warn = a.hinweis(bild(durchgang=Z.LAEUFT, abgleich_warnung="Abgleich"), benachrichtigung=lage)
    assert warn is not None and warn.fall == "10"
    # ohne die übrigen Fälle (Lauf, Ruhe ohne Hinweis) erscheint Fall 11
    for z in (Z.LAEUFT, Z.BEREIT):
        h = a.hinweis(bild(durchgang=z, betriebsart=Betriebsart.NUR_LESEN), benachrichtigung=lage)
        assert h is not None and h.fall == "11", z


def test_ui_8_standardfehler_im_band_ohne_adresse() -> None:
    lage = a.BenachrichtigungsLage(standard_fehler=f"Datei nicht schreibbar ({ADRESSE})")
    h = a.hinweis(bild(), benachrichtigung=lage)
    assert h is not None and h.fall == "11b" and h.stil == "warn" and not h.alarm
    assert ADRESSE not in h.text and "@" not in h.text
    assert h.text.endswith("Die Wahl gilt weiter für diese Sitzung.")
    assert h.text.startswith(f"{t.symbol('warnung')} Standard nicht gespeichert: ")
    assert [k.schluessel for k in h.knoepfe] == ["verstanden"]


def test_offene_zustellfehler_filtert_tests_erfolge_und_quittierte() -> None:
    z = (
        zust(1),
        zust(2, ZustellStatus.FEHLER),
        zust(3, ZustellStatus.FEHLER, anlass=Anlass.TEST),
        zust(4, ZustellStatus.VERWORFEN, empfaenger="B. Beispiel"),
    )
    b = ben(zustellungen=z)
    offen = a.offene_zustellfehler(b, frozenset())
    assert [x.nummer for x in offen] == [2, 4]
    quittiert = frozenset({a.zustell_schluessel(z[1])})
    assert [x.nummer for x in a.offene_zustellfehler(b, quittiert)] == [4]
    assert a.offene_zustellfehler(None, frozenset()) == ()


def test_testnachricht_ergebnistext() -> None:
    ok = (zust(1, anlass=Anlass.TEST), zust(1, anlass=Anlass.TEST, empfaenger="B. Beispiel"))
    assert a.testnachricht_ergebnis_text(ok).endswith(
        "Testnachricht an Outlook übergeben: A. Beispiel, B. Beispiel."
    )
    gemischt = (
        zust(1, anlass=Anlass.TEST),
        zust(1, ZustellStatus.FEHLER, empfaenger="B. Beispiel", anlass=Anlass.TEST, detail="RPC"),
    )
    text = a.testnachricht_ergebnis_text(gemischt)
    assert "B. Beispiel: nicht übergeben: RPC" in text and "A. Beispiel" in text
    assert "kein Ergebnis" in a.testnachricht_ergebnis_text(())


def test_symbole_haben_ascii_rueckfall() -> None:
    assert set(t.SYMBOLE_ASCII) == set(t.SYMBOLE_UNICODE)
    assert t.SYMBOLE_UNICODE["brief"] == "✉" and t.SYMBOLE_ASCII["brief"]
