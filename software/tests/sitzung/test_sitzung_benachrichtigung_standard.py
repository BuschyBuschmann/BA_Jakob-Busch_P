"""A6-2: Sitzung speichert den Standard nur auf Aufruf und liefert das Benachrichtigungsbild."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.benachrichtigung import (
    AttrappenModus,
    Benachrichtiger,
    MailAttrappe,
    lade_adressbuch,
)
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung, ZustellStatus

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")
ADRESSEN = ("daniel@example.invalid", "florian@example.invalid", "anna@example.invalid")
BUCH = {
    "art": "ldv-benachrichtigung",
    "schema_version": 1,
    "adressbuch": {
        "Daniel": {"outlook": ADRESSEN[0]},
        "Florian": {"outlook": ADRESSEN[1]},
        "Anna": {"outlook": ADRESSEN[2]},
    },
    "standard": ["Daniel", "Florian"],
}


def _sitzung(
    tmp_path: Path, modus: AttrappenModus = AttrappenModus.OK, *, aus: bool = False
) -> tuple[Sitzung, Path, MailAttrappe | None]:
    datei = tmp_path / "benachrichtigung.json"
    datei.write_text(json.dumps(BUCH, indent=2), encoding="utf-8")
    uhr = Testuhr()
    kanal = MailAttrappe("outlook", modus=modus)
    b = None if aus else Benachrichtiger([kanal], lade_adressbuch(datei), frist_s=5, uhr=uhr)

    def fabrik(art: Betriebsart) -> Messgeraet:
        return Simulator(
            uhr.monotonic,
            betriebsart=art.value,
            konfiguration=SimulatorKonfiguration(generatoren_an=False),
        )

    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    s = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        konfiguration_info={"pfad": None},
        benachrichtiger=b,
    )
    s.verarbeite()
    return s, datei, None if aus else kanal


def test_waehlen_schreibt_nie_speichern_nur_auf_aufruf(tmp_path: Path) -> None:
    s, datei, _kanal = _sitzung(tmp_path)
    vorher = datei.read_bytes()
    s.waehle_empfaenger("Anna")
    s.waehle_keine_empfaenger()
    s.waehle_standard_empfaenger()
    s.waehle_empfaenger("Anna", "Daniel")
    assert datei.read_bytes() == vorher
    s.speichere_standard_empfaenger()
    assert lade_adressbuch(datei).standard == ("Anna", "Daniel")
    assert s.benachrichtigung_bild().standard == ("Anna", "Daniel")
    arten = [e.art for e in s.hole_ereignisse()]
    assert "benachrichtigung_standard" in arten
    s.schliesse_benachrichtigung(0.1)


def test_speichern_fuehrt_den_sha_im_protokoll_nach(tmp_path: Path) -> None:
    s, datei, _kanal = _sitzung(tmp_path)
    s.waehle_keine_empfaenger()
    s.speichere_standard_empfaenger()
    info = s.zustandsbild().konfiguration
    assert info is not None
    sha = hashlib.sha256(datei.read_bytes()).hexdigest()
    assert json.dumps(info).count(sha) == 1
    s.schliesse_benachrichtigung(0.1)


def test_speichern_bei_geaenderter_datei_wirft_valueerror_und_wahl_bleibt(tmp_path: Path) -> None:
    s, datei, _kanal = _sitzung(tmp_path)
    s.waehle_empfaenger("Anna")
    fremd = datei.read_bytes() + b"\n"
    datei.write_bytes(fremd)
    with pytest.raises(ValueError, match="geändert") as fehler:
        s.speichere_standard_empfaenger()
    assert datei.read_bytes() == fremd and s.empfaenger_namen == ("Anna",)
    assert not any(a in str(fehler.value) for a in ADRESSEN)
    s.schliesse_benachrichtigung(0.1)


def test_speichern_ohne_benachrichtigung_ist_valueerror(tmp_path: Path) -> None:
    s, datei, _ = _sitzung(tmp_path, aus=True)
    vorher = datei.read_bytes()
    with pytest.raises(ValueError, match="aus"):
        s.speichere_standard_empfaenger()
    assert datei.read_bytes() == vorher


def test_bild_ohne_benachrichtigung_und_mit_adressbuchfehler(tmp_path: Path) -> None:
    s, _datei, _ = _sitzung(tmp_path, aus=True)
    bild = s.benachrichtigung_bild()
    assert not bild.aktiv and bild.adressbuch_fehler is None and bild.namen == ()
    uhr = Testuhr()
    s2 = Sitzung(
        geraete_fabrik=lambda art: Simulator(uhr.monotonic, betriebsart=art.value),
        uhr=uhr,
        build_info=GIT,
        benachrichtigung_fehler="Adressbuch nicht lesbar: x.json",
    )
    bild2 = s2.benachrichtigung_bild()
    assert not bild2.aktiv and bild2.adressbuch_fehler == "Adressbuch nicht lesbar: x.json"


def test_bild_enthaelt_namen_wahl_kanaele_und_zustellungen_aber_keine_adresse(
    tmp_path: Path,
) -> None:
    s, _datei, kanal = _sitzung(tmp_path)
    assert kanal is not None
    bild = s.benachrichtigung_bild()
    assert bild.aktiv and bild.speicherbar
    assert bild.namen == ("Daniel", "Florian", "Anna")
    assert bild.gewaehlt == ("Daniel", "Florian") == bild.standard
    assert [k.name for k in bild.kanaele] == ["outlook"] and bild.kanaele[0].letzte is None
    s.sende_testnachricht(warte=True)
    bild = s.benachrichtigung_bild()
    assert len(bild.zustellungen) == 2 and bild.ausstehend == 0
    assert all(z.status is ZustellStatus.UEBERGEBEN for z in bild.zustellungen)
    assert bild.kanaele[0].letzte is bild.zustellungen[-1] and not bild.kanaele[0].haengt
    assert not any(a in repr(bild) for a in ADRESSEN)
    s.schliesse_benachrichtigung(0.1)


def test_bild_zeigt_haengenden_kanal_und_ausstehende(tmp_path: Path) -> None:
    uhr = Testuhr()
    datei = tmp_path / "b.json"
    datei.write_text(json.dumps(BUCH), encoding="utf-8")
    kanal = MailAttrappe("outlook", modus=AttrappenModus.HAENGT)
    b = Benachrichtiger([kanal], lade_adressbuch(datei), frist_s=0.2, uhr=uhr)
    s = Sitzung(
        geraete_fabrik=lambda art: Simulator(uhr.monotonic, betriebsart=art.value),
        uhr=uhr,
        build_info=GIT,
        benachrichtiger=b,
    )
    s.sende_testnachricht(warte=False)
    assert s.benachrichtigung_bild().ausstehend >= 1
    assert b.warte_leer(5)
    bild = s.benachrichtigung_bild()
    assert bild.kanaele[0].haengt
    assert {z.status for z in bild.zustellungen} <= {
        ZustellStatus.ZEITLIMIT,
        ZustellStatus.VERWORFEN,
    }
    kanal.gib_frei()
    s.schliesse_benachrichtigung(0.5)
