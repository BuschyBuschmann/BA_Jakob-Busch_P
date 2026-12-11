"""R-025 (Paket A6): Benachrichtigung aus dem Skript (Empfängerwahl, Testnachricht, Beenden)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest
from skript_hilfen import GIT, messdaten, oeffne_sync, set_datei, skript_datei, sperrdatei

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.benachrichtigung import (
    AttrappenModus,
    Benachrichtiger,
    MailAttrappe,
    ZustellStatus,
    pruefe_adressbuch,
)
from ldv_automation.geraet.simulator import Simulator
from ldv_automation.konfig import lade_konfig
from ldv_automation.sitzung import Sitzung
from ldv_automation.skript import SkriptSitzung, an
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

ENDUNG = "example.invalid"
BUCH = {
    "art": "ldv-benachrichtigung",
    "schema_version": 1,
    "adressbuch": {
        "Daniel": {"outlook": f"daniel@{ENDUNG}", "attrappe": f"daniel@{ENDUNG}"},
        "Florian": {"outlook": f"florian@{ENDUNG}", "attrappe": f"florian@{ENDUNG}"},
        "Anna": {"outlook": f"anna@{ENDUNG}", "attrappe": f"anna@{ENDUNG}"},
    },
    "standard": ["Daniel", "Florian"],
}


def _huelle(
    tmp_path: Path, modus: AttrappenModus = AttrappenModus.OK, frist_s: float = 5.0
) -> tuple[SkriptSitzung, Benachrichtiger, MailAttrappe]:
    uhr = Testuhr()
    kanal = MailAttrappe("outlook", modus=modus)
    b = Benachrichtiger([kanal], pruefe_adressbuch(BUCH), frist_s=frist_s, uhr=uhr)
    sitzung = Sitzung(
        geraete_fabrik=lambda art: Simulator(uhr.monotonic, betriebsart=art.value),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        betriebssperre=Betriebssperre(
            sperrdatei(tmp_path), ART_SKRIPT, str(skript_datei(tmp_path))
        ),
        benachrichtiger=b,
    )
    huelle = an(sitzung, synchron=True, simulator=True, uhr=uhr, skript_pfad=skript_datei(tmp_path))
    return huelle, b, kanal


def test_skript_waehlt_empfaenger_sendet_test_und_liest_zustellungen(tmp_path: Path) -> None:
    huelle, _, kanal = _huelle(tmp_path)
    with huelle as s:
        s.benachrichtige_an("Anna")
        ergebnisse = s.sende_testnachricht()
        assert [(z.empfaenger, z.status) for z in ergebnisse] == [
            ("Anna", ZustellStatus.UEBERGEBEN)
        ]
        assert s.zustellungen() == ergebnisse
        s.benachrichtige_standard()
        assert len(s.sende_testnachricht()) == 2
        s.benachrichtige_aus()
        with pytest.raises(ValueError, match="kein Empfänger"):
            s.sende_testnachricht()
        with pytest.raises(ValueError, match="Unbekannter Empfänger"):
            s.benachrichtige_an("niemand@example.invalid")
    assert [g.empfaenger for g in kanal.gesendet] == ["Anna", "Daniel", "Florian"]
    assert all(g.nachricht.anlass.value == "test" for g in kanal.gesendet)


def test_durchgang_aus_dem_skript_sendet_eine_nachricht_je_messung(tmp_path: Path) -> None:
    huelle, b, kanal = _huelle(tmp_path)
    with huelle as s:
        for name in ("M1", "M2", "M3"):
            s.messung(name, set_datei(tmp_path))
        s.benachrichtige_an("Daniel")
        bericht = s.messen()
        assert bericht.vollstaendig
        assert b.warte_leer(5)
    assert [g.nachricht.anlass.value for g in kanal.gesendet] == [
        "messung_fertig",
        "messung_fertig",
        "messung_fertig",
        "durchgang_fertig",
    ]


def test_beenden_wartet_hoechstens_die_frist_auf_ausstehende_nachrichten(tmp_path: Path) -> None:
    huelle, _, kanal = _huelle(tmp_path, AttrappenModus.LANGSAM, frist_s=3.0)
    kanal.verzoegerung_s = 0.15
    t0 = time.perf_counter()
    with huelle as s:
        s.benachrichtige_an("Daniel")
        for _ in range(4):
            s.sitzung.sende_testnachricht(warte=False)
    dauer = time.perf_counter() - t0
    assert len(kanal.gesendet) == 4  # beim Verlassen noch ausgeliefert (Flush)
    assert dauer < 3.0


def test_beenden_mit_haengendem_kanal_ueberschreitet_die_frist_nicht(tmp_path: Path) -> None:
    huelle, _, kanal = _huelle(tmp_path, AttrappenModus.HAENGT, frist_s=0.5)
    t0 = time.perf_counter()
    with huelle as s:
        s.benachrichtige_an("Daniel")
        s.sitzung.sende_testnachricht(warte=False)
        assert kanal.aufruf_beginn.wait(5)
        s.sitzung.sende_testnachricht(warte=False)
    dauer = time.perf_counter() - t0
    assert dauer < 3.0, dauer  # Frist 0,5 s plus Auslaufzeit, nicht unbegrenzt
    kanal.gib_frei()


def test_beenden_meldet_nicht_mehr_bearbeitete_nachrichten_als_warnung(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, _, _ = _huelle(tmp_path)
    with huelle as s:
        s.sitzung.schliesse_benachrichtigung = lambda timeout_s=None: 2  # type: ignore[method-assign]
    assert "Benachrichtigung: 2 Nachricht(en) nicht mehr bearbeitet" in capsys.readouterr().err


def test_oeffne_mit_konfiguration_attrappe_baut_benachrichtigung(tmp_path: Path) -> None:
    buch = tmp_path / "benachrichtigung.json"
    buch.write_text(json.dumps(BUCH), encoding="utf-8")
    konfig = tmp_path / "messrechner.json"
    konfig.write_text(
        json.dumps(
            {
                "art": "ldv-messrechner-konfig",
                "schema_version": 1,
                "email_kanal": "attrappe",
                "benachrichtigung_frist_s": 2,
                "benachrichtigung_datei": str(buch),
            }
        ),
        encoding="utf-8",
    )
    with oeffne_sync(tmp_path, konfig=konfig) as s:
        assert s.sitzung.benachrichtigung_aktiv
        assert s.sitzung.empfaenger_namen == ("Daniel", "Florian")
        s.messung("M1", set_datei(tmp_path))
        s.messen()
        ergebnisse = s.sende_testnachricht()
        assert {z.status for z in ergebnisse} == {ZustellStatus.UEBERGEBEN}
        konfig_info = s.sitzung.zustandsbild().konfiguration
        assert konfig_info is not None
        kanaele: dict[str, Any] = konfig_info["benachrichtigung"]  # type: ignore[assignment]
        assert kanaele["kanaele"] == ["attrappe"] and len(kanaele["adressbuch_sha256"]) == 64
        assert ENDUNG not in str(s.sitzung.zustandsbild().konfiguration)
    # Konfigurationsdatei und Messprotokoll enthalten keine Adresse; nur Kanal, Namen, SHA-256.
    assert ENDUNG not in konfig.read_text(encoding="utf-8")
    assert lade_konfig(konfig).protokoll_info()["werte"]["email_kanal"] == "attrappe"  # type: ignore[index]


def test_oeffne_ohne_email_kanal_hat_keine_benachrichtigung(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        assert not s.sitzung.benachrichtigung_aktiv
        with pytest.raises(ValueError, match="email_kanal"):
            s.benachrichtige_an("Daniel")
        assert s.zustellungen() == ()
