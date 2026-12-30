"""Konfigurationsdatei des Messrechners (K-U5): Prüfung, Verdrahtung, Protokoll."""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import ldv_automation.__main__ as einstieg
from ldv_automation.ablauf.abgleich import AbgleichModus, AbgleichRegel
from ldv_automation.benachrichtigung import AdressbuchFehler
from ldv_automation.geraet.com.adapter import PsvComGeraet
from ldv_automation.geraet.com.richtlinie import STANDARD_LADEMASKE
from ldv_automation.gui.anzeige import konfiguration_text
from ldv_automation.konfig import STANDARD, KonfigFehler, lade_konfig, pruefe_konfig
from ldv_automation.sitzung import Betriebsart
from ldv_automation.zusammenbau import baue_benachrichtiger

BEISPIEL = Path(__file__).resolve().parent.parent / "konfig" / "beispiel_messrechner.json"
KOPF: dict[str, Any] = {"art": "ldv-messrechner-konfig", "schema_version": 1}


def _datei(tmp_path: Path, **werte: Any) -> Path:
    pfad = tmp_path / "messrechner.json"
    pfad.write_text(json.dumps({**KOPF, **werte}), encoding="utf-8")
    return pfad


def test_beispieldatei_entspricht_den_standardwerten() -> None:
    k = lade_konfig(BEISPIEL)
    assert k.pfad == str(BEISPIEL) and k.sha256 == hashlib.sha256(BEISPIEL.read_bytes()).hexdigest()
    werte = {
        f: getattr(k, f)
        for f in (
            "validator_rueckfall_direkt",
            "lademaske",
            "aufruf_grenze_s",
            "aufruf_warnung_s",
            "stop_frist_s",
            "scan_anlauf_frist_s",
            "scan_ruhe_s",
            "standard_zeitlimit_s",
        )
    }
    assert werte == {f: getattr(STANDARD, f) for f in werte}
    assert STANDARD.lademaske == STANDARD_LADEMASKE
    # Standards entsprechen den bisherigen Vorgaben von Steuerung und Sitzung
    ablauf = STANDARD.ablauf_konfiguration()
    assert (ablauf.aufruf_grenze_s, ablauf.stop_frist_s, ablauf.zeitlimit_s) == (60.0, 10.0, 600.0)


def test_nur_kopf_ergibt_standardwerte_und_werte_werden_uebernommen(tmp_path: Path) -> None:
    assert pruefe_konfig(dict(KOPF)) == STANDARD
    k = lade_konfig(
        _datei(
            tmp_path,
            validator_rueckfall_direkt=True,
            lademaske=["Acquisition", "APS"],
            aufruf_grenze_s=90,
            aufruf_warnung_s=8.5,
            stop_frist_s=20,
            scan_anlauf_frist_s=30,
            scan_ruhe_s=4,
            standard_zeitlimit_s=1200,
        )
    )
    assert k.validator_rueckfall_direkt and k.lademaske == 2 | 312
    assert k.ablauf_konfiguration().aufruf_grenze_s == 90.0
    info = k.protokoll_info()
    assert info["werte"] == {
        "validator_rueckfall_direkt": True,
        "lademaske": "Acquisition|APS",
        "aufruf_grenze_s": 90.0,
        "aufruf_warnung_s": 8.5,
        "stop_frist_s": 20.0,
        "scan_anlauf_frist_s": 30.0,
        "scan_ruhe_s": 4.0,
        "standard_zeitlimit_s": 1200.0,
        "abgleich_pruefung": "aus",
        "abgleich_qualitaet_max_m": None,
        "abgleich_position_max_m": None,
        "abgleich_winkel_max_rad": None,
        "abgleich_2d_pruefen": False,
        "generator_amplitude_max_v": None,
        "einstellungen_sichern": True,
        "email_kanal": "aus",
        "benachrichtigung_frist_s": 30.0,
        "psv_prozessname": "PSV.exe",
    }


def test_abgleich_standard_ist_aus_ohne_grenzen() -> None:
    """R-003b A4/A6: ohne Schlüssel Modus aus und keine Standardgrenzen."""
    regel = STANDARD.abgleich
    assert regel.modus is AbgleichModus.AUS
    assert (regel.qualitaet_max_m, regel.position_max_m, regel.winkel_max_rad) == (None,) * 3
    assert not regel.pruefe_2d
    assert STANDARD.ablauf_konfiguration().abgleich == regel


def test_abgleich_werte_werden_uebernommen_und_ins_protokoll_geschrieben(tmp_path: Path) -> None:
    """Grenzen aus der Datei: gleiche Zahl in AblaufKonfiguration und Protokollinfo (A6)."""
    k = lade_konfig(
        _datei(
            tmp_path,
            abgleich_pruefung="verweigern",
            abgleich_qualitaet_max_m=0.0025,
            abgleich_position_max_m=1,
            abgleich_winkel_max_rad=1e-3,
            abgleich_2d_pruefen=True,
        )
    )
    regel = k.ablauf_konfiguration().abgleich
    assert regel == AbgleichRegel(
        modus=AbgleichModus.VERWEIGERN,
        qualitaet_max_m=0.0025,
        position_max_m=1.0,
        winkel_max_rad=1e-3,
        pruefe_2d=True,
    )
    werte = k.protokoll_info()["werte"]
    assert isinstance(werte, dict)
    assert werte["abgleich_pruefung"] == "verweigern"
    assert werte["abgleich_qualitaet_max_m"] == 0.0025
    assert werte["abgleich_position_max_m"] == 1.0
    assert werte["abgleich_winkel_max_rad"] == 1e-3
    assert werte["abgleich_2d_pruefen"] is True


@pytest.mark.parametrize(
    ("werte", "teil"),
    [
        ({"abgleich_pruefung": "streng"}, "$.abgleich_pruefung: eine von aus, warnen, verweigern"),
        ({"abgleich_pruefung": True}, "$.abgleich_pruefung"),
        ({"abgleich_qualitaet_max_m": 0}, "$.abgleich_qualitaet_max_m: 0 muss endlich und > 0"),
        ({"abgleich_position_max_m": -1e-3}, "$.abgleich_position_max_m"),
        ({"abgleich_winkel_max_rad": True}, "$.abgleich_winkel_max_rad: Zahl erwartet"),
        ({"abgleich_winkel_max_rad": "0.1"}, "$.abgleich_winkel_max_rad: Zahl erwartet"),
        ({"abgleich_2d_pruefen": "ja"}, "$.abgleich_2d_pruefen: true/false erwartet"),
    ],
)
def test_abgleich_ungueltig_mit_json_pfad(tmp_path: Path, werte: dict[str, Any], teil: str) -> None:
    with pytest.raises(KonfigFehler) as fehler:
        lade_konfig(_datei(tmp_path, **werte))
    assert teil in str(fehler.value) and "messrechner.json" in str(fehler.value)


@pytest.mark.parametrize("zahl", ["NaN", "Infinity", "-Infinity"])
def test_abgleich_grenze_nicht_endlich(tmp_path: Path, zahl: str) -> None:
    pfad = tmp_path / "k.json"
    pfad.write_text(
        '{"art": "ldv-messrechner-konfig", "schema_version": 1, '
        f'"abgleich_qualitaet_max_m": {zahl}}}',
        encoding="utf-8",
    )
    with pytest.raises(KonfigFehler, match="abgleich_qualitaet_max_m"):
        lade_konfig(pfad)


def test_abgleich_sehr_grosse_ganzzahl_ist_konfigfehler(tmp_path: Path) -> None:
    pfad = tmp_path / "k.json"
    pfad.write_text(
        '{"art": "ldv-messrechner-konfig", "schema_version": 1, '
        f'"abgleich_qualitaet_max_m": 1{"0" * 400}}}',
        encoding="utf-8",
    )
    with pytest.raises(KonfigFehler, match="abgleich_qualitaet_max_m"):
        lade_konfig(pfad)


def test_abgleich_null_ist_keine_grenze_und_protokoll_info_ist_zurueckkopierbar(
    tmp_path: Path,
) -> None:
    k = lade_konfig(
        _datei(
            tmp_path,
            abgleich_qualitaet_max_m=None,
            abgleich_position_max_m=None,
            abgleich_winkel_max_rad=None,
        )
    )
    assert k.abgleich.qualitaet_max_m is None and k.abgleich.winkel_max_rad is None
    info: Any = k.protokoll_info()
    werte = {s: w for s, w in info["werte"].items() if s.startswith("abgleich_")}
    k2 = lade_konfig(_datei(tmp_path, **werte))
    assert k2.abgleich == k.abgleich


def test_abgleich_grosse_grenze_hat_keine_obergrenze(tmp_path: Path) -> None:
    k = lade_konfig(_datei(tmp_path, abgleich_position_max_m=1e9))
    assert k.abgleich.position_max_m == 1e9


@pytest.mark.parametrize(
    ("werte", "teil"),
    [
        ({"tippfehler_s": 1}, "unbekannte Schlüssel ['tippfehler_s']"),
        ({"art": "x"}, "$.art"),
        ({"schema_version": 2}, "$.schema_version"),
        ({"schema_version": True}, "$.schema_version"),
        ({"validator_rueckfall_direkt": "ja"}, "$.validator_rueckfall_direkt"),
        ({"aufruf_grenze_s": "60"}, "$.aufruf_grenze_s: Zahl erwartet"),
        ({"aufruf_grenze_s": True}, "$.aufruf_grenze_s: Zahl erwartet"),
        ({"aufruf_grenze_s": 0}, "außerhalb 1 … 3600 s"),
        ({"stop_frist_s": 601}, "$.stop_frist_s"),
        ({"scan_anlauf_frist_s": 0}, "$.scan_anlauf_frist_s"),
        ({"scan_ruhe_s": 0.1}, "$.scan_ruhe_s"),
        ({"stop_frist_s": 10**400}, "$.stop_frist_s"),
        ({"generator_amplitude_max_v": 10**400}, "$.generator_amplitude_max_v"),
        ({"standard_zeitlimit_s": 1e9}, "$.standard_zeitlimit_s"),
        ({"aufruf_warnung_s": 70, "aufruf_grenze_s": 60}, "nicht größer als aufruf_grenze_s"),
        ({"lademaske": []}, "$.lademaske: nicht leere Liste"),
        ({"lademaske": "Acquisition"}, "$.lademaske: nicht leere Liste"),
        ({"lademaske": ["Acquisition", "Kamera"]}, "$.lademaske[1]: unbekannte Gruppe"),
        ({"lademaske": ["Camera"]}, "nicht freigegeben"),
        ({"lademaske": ["Acquisition", "Windows"]}, "nicht freigegeben"),
    ],
)
def test_strenge_pruefung(tmp_path: Path, werte: dict[str, Any], teil: str) -> None:
    with pytest.raises(KonfigFehler) as fehler:
        lade_konfig(_datei(tmp_path, **werte))
    assert teil in str(fehler.value) and "messrechner.json" in str(fehler.value)


def test_nan_und_kein_objekt(tmp_path: Path) -> None:
    pfad = tmp_path / "k.json"
    pfad.write_text(
        '{"art": "ldv-messrechner-konfig", "schema_version": 1, "stop_frist_s": NaN}',
        encoding="utf-8",
    )
    with pytest.raises(KonfigFehler, match="stop_frist_s"):
        lade_konfig(pfad)
    pfad.write_text("[]", encoding="utf-8")
    with pytest.raises(KonfigFehler, match="JSON-Objekt erwartet"):
        lade_konfig(pfad)
    pfad.write_text("{kaputt", encoding="utf-8")
    with pytest.raises(KonfigFehler, match="kein gültiges JSON"):
        lade_konfig(pfad)
    with pytest.raises(KonfigFehler, match="nicht lesbar"):
        lade_konfig(tmp_path / "fehlt.json")


def test_main_bricht_bei_ungueltiger_datei_ab(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pfad = _datei(tmp_path, stop_frist_s=-1)
    assert einstieg.main(["selbsttest", "--konfig", str(pfad)]) == 2
    assert einstieg.main(["gui", "--konfig", str(pfad)]) == 2
    err = capsys.readouterr().err
    assert err.count("Abbruch: Konfigurationsdatei") == 2 and "$.stop_frist_s" in err


def test_selbsttest_mit_konfig_schreibt_sie_in_die_protokolle(tmp_path: Path) -> None:
    pfad = _datei(tmp_path, standard_zeitlimit_s=123, aufruf_grenze_s=30, aufruf_warnung_s=3)
    ordner = tmp_path / "ergebnis"
    ordner.mkdir()
    assert einstieg.main(["selbsttest", "--ordner", str(ordner), "--konfig", str(pfad)]) == 0
    protokolle = sorted(ordner.glob("*/*.protokoll.json"))
    assert len(protokolle) == 4
    k = json.loads(protokolle[0].read_text(encoding="utf-8"))["konfiguration"]
    assert k["pfad"] == str(pfad.resolve())
    assert k["sha256"] == hashlib.sha256(pfad.read_bytes()).hexdigest()
    assert k["werte"]["standard_zeitlimit_s"] == 123.0
    assert json.loads(protokolle[0].read_text(encoding="utf-8"))["zeitlimit_s"] == 123.0
    ereignisse = (protokolle[0].parent / "durchgang.ereignisse.jsonl").read_text("utf-8")
    start = json.loads(ereignisse.splitlines()[0])
    assert start["art"] == "durchgang_start" and start["konfiguration"] == k


def test_selbsttest_ohne_konfig_protokolliert_standardwerte(tmp_path: Path) -> None:
    assert einstieg.selbsttest(tmp_path, ausgabe=lambda _z: None) == 0
    p = next(tmp_path.glob("*/*.protokoll.json"))
    k = json.loads(p.read_text(encoding="utf-8"))["konfiguration"]
    assert k == STANDARD.protokoll_info()


def test_gui_sitzung_und_com_fabrik_uebernehmen_die_werte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pfad = _datei(
        tmp_path,
        validator_rueckfall_direkt=True,
        lademaske=["Acquisition"],
        aufruf_warnung_s=7,
        standard_zeitlimit_s=300,
    )
    k = lade_konfig(pfad)
    args = einstieg.baue_parser().parse_args(["gui", "--konfig", str(pfad)])
    s = einstieg.erzeuge_sitzung(args, konfig=k)
    bild = s.zustandsbild()
    assert bild.standard_zeitlimit_s == 300.0
    assert bild.konfiguration == k.protokoll_info()
    assert s._warnung_s == 7.0

    import ldv_automation.geraet.com.pywin32_bindung as pb

    class Attrappe:
        pass

    monkeypatch.setattr(pb, "Pywin32Bindung", Attrappe)
    fabrik = einstieg.erzeuge_fabrik(
        psv=True, start_psv_erlaubt=False, messdaten_wurzel=lambda: None, konfig=k
    )
    geraet = fabrik(Betriebsart.NUR_LESEN)
    assert isinstance(geraet, PsvComGeraet)
    assert geraet.lademaske == 2 and geraet._konf.validator_rueckfall_direkt


def test_konfiguration_text() -> None:
    assert konfiguration_text(None).startswith("keine Angabe")
    text = konfiguration_text(STANDARD.protokoll_info())
    assert text.startswith("Standardwerte (keine Konfigurationsdatei)")
    assert "standard_zeitlimit_s: 600.0" in text
    datei = konfiguration_text({"pfad": "D:/k.json", "sha256": "ab" * 32, "werte": None})
    assert datei == "Datei: D:/k.json (SHA-256 abababababab…)"


def test_generator_amplitude_max_v_hat_keinen_standard_und_wird_uebernommen(
    tmp_path: Path,
) -> None:
    """PL-090 M8 / O16: ohne Schlüssel keine Grenze (Anregung bleibt gesperrt)."""
    assert STANDARD.generator_amplitude_max_v is None
    assert lade_konfig(_datei(tmp_path)).generator_amplitude_max_v is None
    assert (
        lade_konfig(_datei(tmp_path, generator_amplitude_max_v=None)).generator_amplitude_max_v
        is None
    )
    k = lade_konfig(_datei(tmp_path, generator_amplitude_max_v=1.25))
    assert k.generator_amplitude_max_v == 1.25
    assert k.protokoll_info()["werte"]["generator_amplitude_max_v"] == 1.25  # type: ignore[index]


@pytest.mark.parametrize("wert", [0, -1.0, "1.0", True, [1.0]])
def test_generator_amplitude_max_v_ungueltig(tmp_path: Path, wert: Any) -> None:
    with pytest.raises(KonfigFehler, match="generator_amplitude_max_v"):
        lade_konfig(_datei(tmp_path, generator_amplitude_max_v=wert))


@pytest.mark.parametrize("zahl", ["NaN", "Infinity", "-Infinity"])
def test_generator_amplitude_max_v_nicht_endlich(tmp_path: Path, zahl: str) -> None:
    pfad = tmp_path / "k.json"
    pfad.write_text(
        '{"art": "ldv-messrechner-konfig", "schema_version": 1, '
        f'"generator_amplitude_max_v": {zahl}}}',
        encoding="utf-8",
    )
    with pytest.raises(KonfigFehler, match="generator_amplitude_max_v"):
        lade_konfig(pfad)


def test_ablauf_konfiguration_sichert_einstellungen_standardmaessig_als_nachweis() -> None:
    """Befund 3a: Über die Oberfläche entstand kein Nachweis-.set (Schalter nie gesetzt)."""
    assert STANDARD.ablauf_konfiguration().einstellungen_sichern is True
    aus = pruefe_konfig({**KOPF, "einstellungen_sichern": False})
    assert aus.einstellungen_sichern is False
    assert aus.ablauf_konfiguration().einstellungen_sichern is False
    assert pruefe_konfig(KOPF).einstellungen_sichern is True
    with pytest.raises(KonfigFehler):
        pruefe_konfig({**KOPF, "einstellungen_sichern": "ja"})


# --- Benachrichtigung (R-025, Paket A6) ---------------------------------------------------


def test_benachrichtigung_standard_ist_aus_ohne_datei() -> None:
    assert STANDARD.email_kanal == "aus" and STANDARD.benachrichtigung_datei is None
    assert STANDARD.benachrichtigung_frist_s == 30.0
    werte = STANDARD.protokoll_info()["werte"]
    assert werte["email_kanal"] == "aus" and werte["benachrichtigung_frist_s"] == 30.0  # type: ignore[index]
    assert "benachrichtigung_datei" not in werte  # type: ignore[operator]  # Pfad bleibt aus dem Protokoll


@pytest.mark.parametrize("kanal", ["outlook", "attrappe"])
def test_email_kanal_mit_datei_wird_uebernommen(tmp_path: Path, kanal: str) -> None:
    datei = str(tmp_path / "benachrichtigung.json")
    k = lade_konfig(
        _datei(
            tmp_path,
            email_kanal=kanal,
            benachrichtigung_frist_s=12.5,
            benachrichtigung_datei=datei,
        )
    )
    assert (k.email_kanal, k.benachrichtigung_frist_s, k.benachrichtigung_datei) == (
        kanal,
        12.5,
        datei,
    )
    assert k.protokoll_info()["werte"]["email_kanal"] == kanal  # type: ignore[index]
    assert datei not in json.dumps(k.protokoll_info())  # nur Kanal und Frist, kein Pfad


def test_email_kanal_aus_darf_eine_datei_nennen(tmp_path: Path) -> None:
    k = pruefe_konfig({**KOPF, "benachrichtigung_datei": str(tmp_path / "b.json")})
    assert k.email_kanal == "aus" and k.benachrichtigung_datei


@pytest.mark.parametrize(
    ("werte", "teil"),
    [
        ({"email_kanal": "webex"}, r"\$.email_kanal"),
        ({"email_kanal": True}, r"\$.email_kanal"),
        ({"email_kanal": None}, r"\$.email_kanal"),
        ({"email_kanal": "outlook"}, "benachrichtigung_datei"),
        ({"email_kanal": "attrappe"}, "benachrichtigung_datei"),
        ({"benachrichtigung_datei": 5}, "benachrichtigung_datei"),
        ({"benachrichtigung_datei": ""}, "benachrichtigung_datei"),
        ({"benachrichtigung_datei": "relativ/b.json"}, "absoluter Pfad"),
        ({"benachrichtigung_frist_s": 0.5}, "benachrichtigung_frist_s"),
        ({"benachrichtigung_frist_s": 301}, "benachrichtigung_frist_s"),
        ({"benachrichtigung_frist_s": "30"}, "benachrichtigung_frist_s"),
        ({"benachrichtigung_frist_s": True}, "benachrichtigung_frist_s"),
        ({"benachrichtigung_empfaenger": ["a@example.invalid"]}, "unbekannte Schlüssel"),
        ({"email_adresse": "a@example.invalid"}, "unbekannte Schlüssel"),
    ],
)
def test_benachrichtigung_konfiguration_wird_streng_geprueft(
    tmp_path: Path, werte: dict[str, Any], teil: str
) -> None:
    with pytest.raises(KonfigFehler, match=teil):
        lade_konfig(_datei(tmp_path, **werte))


def test_frist_grenzen_sind_eingeschlossen() -> None:
    assert pruefe_konfig({**KOPF, "benachrichtigung_frist_s": 1}).benachrichtigung_frist_s == 1.0
    assert (
        pruefe_konfig({**KOPF, "benachrichtigung_frist_s": 300}).benachrichtigung_frist_s == 300.0
    )


def test_baue_benachrichtiger_je_email_kanal(tmp_path: Path) -> None:
    buch = tmp_path / "benachrichtigung.json"
    buch.write_text(
        json.dumps(
            {
                "art": "ldv-benachrichtigung",
                "schema_version": 1,
                "adressbuch": {"Daniel": {"outlook": "d@example.invalid"}},
                "standard": ["Daniel"],
            }
        ),
        encoding="utf-8",
    )
    assert baue_benachrichtiger(STANDARD) is None  # aus: weder Outlook noch Datei
    for kanal in ("attrappe", "outlook"):
        k = lade_konfig(
            _datei(
                tmp_path,
                email_kanal=kanal,
                benachrichtigung_datei=str(buch),
                benachrichtigung_frist_s=7,
            )
        )
        b = baue_benachrichtiger(k)
        assert b is not None
        assert b.kanalnamen == (kanal,) and b.frist_s == 7.0
        assert b.empfaenger_namen == ("Daniel",) and b.adressbuch.sha256
        b.schliesse(0.1)


def test_baue_benachrichtiger_ohne_oder_mit_kaputtem_adressbuch_scheitert_laut(
    tmp_path: Path,
) -> None:
    fehlt = lade_konfig(
        _datei(tmp_path, email_kanal="attrappe", benachrichtigung_datei=str(tmp_path / "x.json"))
    )
    with pytest.raises(AdressbuchFehler, match="nicht lesbar"):
        baue_benachrichtiger(fehlt)
    with pytest.raises(ValueError, match="benachrichtigung_datei fehlt"):
        baue_benachrichtiger(dataclasses.replace(fehlt, benachrichtigung_datei=None))


def test_gui_start_mit_kaputtem_adressbuch_startet_ohne_benachrichtigung(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # A6-2 (UI-13, bewusst geändert): Früher brach der Start mit Code 2 ab. Jetzt startet die
    # Oberfläche ohne Benachrichtigung; der adressfreie Grund steht im Benachrichtigungsbild.
    konfig = _datei(
        tmp_path, email_kanal="attrappe", benachrichtigung_datei=str(tmp_path / "fehlt.json")
    )
    erhalten: list[Any] = []

    def merke(sitzung: Any) -> int:
        erhalten.append(sitzung)
        return 0

    monkeypatch.setattr(einstieg, "_starte_gui", merke)
    assert einstieg.main(["gui", "--konfig", str(konfig)]) == 0
    assert "Warnung: Benachrichtigung nicht eingerichtet: Adressbuch nicht lesbar" in (
        capsys.readouterr().err
    )
    bild = erhalten[0].benachrichtigung_bild()
    assert not bild.aktiv and "Adressbuch nicht lesbar" in (bild.adressbuch_fehler or "")
    assert not erhalten[0].benachrichtigung_aktiv


def test_generator_amplitude_max_v_ueber_der_obergrenze_ist_fehler(tmp_path: Path) -> None:
    """A5-3 (ADR-051): Die Obergrenze 10 V ist fest; die Konfiguration kann sie nicht heben."""
    assert (
        lade_konfig(_datei(tmp_path, generator_amplitude_max_v=10.0)).generator_amplitude_max_v
        == 10.0
    )
    for wert in (10.000001, 11.0, 100.0):
        with pytest.raises(KonfigFehler, match="Obergrenze"):
            lade_konfig(_datei(tmp_path, generator_amplitude_max_v=wert))
