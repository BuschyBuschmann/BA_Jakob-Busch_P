"""R-025 (Paket A6): Anlässe der Benachrichtigung in der Ablaufsteuerung.

Die Steuerung meldet je Anlass das Ereignis ``benachrichtigung``; der Versand ist Sache der
Sitzung (siehe ``tests/sitzung/test_sitzung_benachrichtigung.py``). Geprüft wird: genau eine
Meldung je Ereignis, keine bei Trockenläufen und ohne Schalter, nur erlaubte Daten.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung

from ldv_automation.ablauf.fehlerstrategie import FehlerEreignis, FehlerReaktion
from ldv_automation.ablauf.steuerung import (
    DurchgangErgebnis,
    DurchgangZustand,
    Fehlerentscheidung,
)
from ldv_automation.benachrichtigung import Anlass
from ldv_automation.domaene.eintraege import Pausenpunkt
from ldv_automation.geraet.simulator import Haenger, KeineDatei, StartFehler


def _anlaesse(a: Aufbau) -> list[tuple[str, str | None]]:
    """Gemeldete Anlässe als (Anlass, Messungsname) in Reihenfolge."""
    return [
        (str(e.daten["anlass"]), e.daten["messung"])  # type: ignore[misc]
        for e in a.ereignisse
        if e.art == "benachrichtigung"
    ]


def _drei(tmp_path: Path, **kw: object) -> Aufbau:
    return aufbau(
        tmp_path,
        [messung(tmp_path, "M1"), messung(tmp_path, "M2"), messung(tmp_path, "M3")],
        benachrichtigung=True,
        **kw,  # type: ignore[arg-type]
    )


def test_drei_messungen_ergeben_drei_nachrichten_plus_durchgang_fertig(tmp_path: Path) -> None:
    a = _drei(tmp_path)
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _anlaesse(a) == [
        ("messung_fertig", "M1"),
        ("messung_fertig", "M2"),
        ("messung_fertig", "M3"),
        ("durchgang_fertig", None),
    ]
    daten = [e.daten for e in a.ereignisse if e.art == "benachrichtigung"]
    assert all(set(d) == {"anlass", "messung", "durchgang"} for d in daten)
    assert {d["durchgang"] for d in daten} == {"Test"}  # Durchgangsname, kein Pfad
    assert all(Anlass(str(d["anlass"])) for d in daten)


def test_ohne_schalter_gibt_es_keine_benachrichtigungsereignisse(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    a.starte()
    a.steuerung.bis_ruhe()
    assert "benachrichtigung" not in [e.art for e in a.ereignisse]


def test_trockenlauf_sendet_nie(tmp_path: Path) -> None:
    a = _drei(tmp_path)
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert "benachrichtigung" not in [e.art for e in a.ereignisse]


def test_fehler_ohne_haken_genau_eine_nachricht_auch_nach_der_entscheidung(
    tmp_path: Path,
) -> None:
    a = _drei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _anlaesse(a) == [("messung_fehlgeschlagen", "M1")]
    a.steuerung.entscheide(Fehlerentscheidung.UEBERSPRINGEN)
    a.steuerung.bis_ruhe()
    assert _anlaesse(a) == [
        ("messung_fehlgeschlagen", "M1"),  # die Entscheidung erzeugt keine zweite Nachricht
        ("messung_fertig", "M2"),
        ("messung_fertig", "M3"),
        ("durchgang_fertig", None),
    ]


def test_fehler_wiederholen_meldet_den_fehler_einmal_und_danach_den_erfolg(tmp_path: Path) -> None:
    a = _drei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte()
    a.steuerung.bis_ruhe()
    a.steuerung.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    a.steuerung.bis_ruhe()
    assert [x for x, _ in _anlaesse(a)] == [
        "messung_fehlgeschlagen",
        "messung_fertig",
        "messung_fertig",
        "messung_fertig",
        "durchgang_fertig",
    ]


def test_fehler_mit_haken_meldet_uebersprungen_und_laeuft_weiter(tmp_path: Path) -> None:
    a = _drei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert _anlaesse(a) == [
        ("messung_uebersprungen", "M1"),
        ("messung_fertig", "M2"),
        ("messung_fertig", "M3"),
        ("durchgang_fertig", None),
    ]


def test_zeitlimit_mit_haken_ist_genau_eine_nachricht(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1", zeitlimit_s=5.0), messung(tmp_path, "M2")],
        drehbuch=[Haenger(vorgang=0)],
        benachrichtigung=True,
    )
    a.starte(bei_fehler_ueberspringen=True)
    a.steuerung.bis_ruhe()
    assert [x for x, _ in _anlaesse(a)] == [
        "messung_uebersprungen",
        "messung_fertig",
        "durchgang_fertig",
    ]


def test_fehler_mit_abbrechenstrategie_meldet_nur_die_messung_nicht_zusaetzlich_den_durchgang(
    tmp_path: Path,
) -> None:
    class _Abbrechen:
        bezeichnung = "Abbrechen (Test)"

        def entscheide(self, ereignis: FehlerEreignis) -> FehlerReaktion:
            return FehlerReaktion.ABBRECHEN

    a = _drei(tmp_path, drehbuch=[KeineDatei(vorgang=0)], strategie=_Abbrechen())
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _anlaesse(a) == [("messung_abgebrochen", "M1")]


def test_pausenpunkt_wird_gemeldet_ohne_text_des_pausenpunkts(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [
            messung(tmp_path, "M1"),
            Pausenpunkt(text="Umbau: Sensor 7 an C:\\geheim\\pfad"),
            messung(tmp_path, "M2"),
        ],
        benachrichtigung=True,
    )
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_BESTAETIGUNG
    assert _anlaesse(a) == [("messung_fertig", "M1"), ("pausenpunkt", None)]
    a.steuerung.bestaetige()
    a.steuerung.bis_ruhe()
    assert [x for x, _ in _anlaesse(a)] == [
        "messung_fertig",
        "pausenpunkt",
        "messung_fertig",
        "durchgang_fertig",
    ]
    assert "geheim" not in str([e.daten for e in a.ereignisse if e.art == "benachrichtigung"])


def test_abbruch_waehrend_der_messung_meldet_nur_die_messung(tmp_path: Path) -> None:
    a = _drei(tmp_path)
    a.starte()
    a.laufe_bis(lambda: a.steuerung.braucht_takt())  # M1 läuft im Scan
    a.steuerung.brich_ab()
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _anlaesse(a) == [("messung_abgebrochen", "M1")]


def test_abbruch_im_pausenpunkt_meldet_den_durchgang(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [Pausenpunkt(text="P"), messung(tmp_path, "M1")],
        benachrichtigung=True,
    )
    a.starte()
    a.steuerung.bis_ruhe()
    a.steuerung.brich_ab()
    a.steuerung.bis_ruhe()
    assert _anlaesse(a) == [("pausenpunkt", None), ("durchgang_abgebrochen", None)]


def test_abbruch_nach_fehler_meldet_fehler_und_dann_den_durchgang(tmp_path: Path) -> None:
    a = _drei(tmp_path, drehbuch=[StartFehler(vorgang=0)])
    a.starte()
    a.steuerung.bis_ruhe()
    a.steuerung.entscheide(Fehlerentscheidung.ABBRECHEN)
    a.steuerung.bis_ruhe()
    assert _anlaesse(a) == [("messung_fehlgeschlagen", "M1"), ("durchgang_abgebrochen", None)]


def test_geraet_unklar_wird_einmal_gemeldet_auch_nach_dem_trennen(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1", zeitlimit_s=5.0), messung(tmp_path, "M2")],
        drehbuch=[Haenger(vorgang=0, stop_wirkt=False)],
        benachrichtigung=True,
    )
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert _anlaesse(a) == [("geraet_unklar", "M1")]
    a.steuerung.trenne()
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.GERAET_UNKLAR
    assert _anlaesse(a) == [("geraet_unklar", "M1")]  # kein zweiter Hinweis auf denselben Vorfall


def test_messung_fertig_waehrend_abbruch_meldet_beide_ereignisse(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1"), messung(tmp_path, "M2")],
        benachrichtigung=True,
    )
    a.starte()
    a.laufe_bis(lambda: a.steuerung.braucht_takt() and a.uhr.monotonic() >= 8.5)
    a.uhr.vorstellen(5.0)
    a.steuerung.brich_ab()
    a.steuerung.bis_ruhe()
    assert _anlaesse(a) == [("messung_fertig", "M1"), ("durchgang_abgebrochen", None)]


def test_nachrichten_stehen_im_ereignisprotokoll_ohne_pfade(tmp_path: Path) -> None:
    a = _drei(tmp_path)
    a.starte()
    a.steuerung.bis_ruhe()
    zeilen = [z for z in a.ereignisprotokoll() if z["art"] == "benachrichtigung"]
    assert len(zeilen) == 4
    assert all(str(tmp_path) not in str(z) for z in zeilen)


def test_schreiben_ins_ereignisprotokoll_aus_fremdem_thread(tmp_path: Path) -> None:
    a = _drei(tmp_path)
    assert a.steuerung.schreibe_ins_ereignisprotokoll("x", "kein Durchgang") is False
    a.starte()
    a.steuerung.schritt()  # Durchgang starten: das Ereignisprotokoll wird angelegt
    assert a.steuerung.schreibe_ins_ereignisprotokoll("benachrichtigung_zustellung", "T", k=1)
    a.steuerung.bis_ruhe()
    zeilen = [z for z in a.ereignisprotokoll() if z["art"] == "benachrichtigung_zustellung"]
    assert zeilen and zeilen[0]["k"] == 1
    # Nach dem Durchgangsende ist das Protokoll geschlossen: nichts mehr schreiben, kein Fehler.
    assert a.steuerung.schreibe_ins_ereignisprotokoll("benachrichtigung_zustellung", "T") is False


def test_schreibfehler_im_ereignisprotokoll_bleibt_folgenlos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _drei(tmp_path)
    a.starte()
    a.steuerung.schritt()
    protokoll = a.steuerung._ereignisprotokoll
    assert protokoll is not None

    def kaputt(*_a: object, **_k: object) -> None:
        raise OSError("Platte voll")

    monkeypatch.setattr(protokoll, "schreibe", kaputt)
    assert a.steuerung.schreibe_ins_ereignisprotokoll("x", "y") is False


def test_konfiguration_info_laesst_sich_ersetzen(tmp_path: Path) -> None:
    a = _drei(tmp_path)
    a.steuerung.setze_konfiguration_info({"benachrichtigung": {"empfaenger": ["Anna"]}})
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.protokoll("2026-11-02_Messergebnis")["konfiguration"] == {
        "benachrichtigung": {"empfaenger": ["Anna"]}
    }
