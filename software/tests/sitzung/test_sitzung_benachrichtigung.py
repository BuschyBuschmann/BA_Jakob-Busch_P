"""R-025 (Paket A6): Sitzung und Benachrichtiger zusammen (Attrappe, Testuhr, Simulator).

Geprüft wird die Verdrahtung: Anlässe der Steuerung werden zu Nachrichten, der Versand
blockiert die Messung nie, Zustellfehler halten nichts an, Adressen gelangen in kein Protokoll.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangErgebnis
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.benachrichtigung import (
    AttrappenModus,
    Benachrichtiger,
    MailAttrappe,
    ZustellStatus,
    pruefe_adressbuch,
)
from ldv_automation.domaene.eintraege import Messung, Pausenpunkt
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration, StartFehler
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.sperre import ART_OBERFLAECHE, Betriebssperre

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")
ENDUNG = "example.invalid"
BUCH = {
    "art": "ldv-benachrichtigung",
    "schema_version": 1,
    "adressbuch": {
        "Daniel": {"outlook": f"daniel@{ENDUNG}"},
        "Florian": {"outlook": f"florian@{ENDUNG}"},
        "Anna": {"outlook": f"anna@{ENDUNG}"},
    },
    "standard": ["Daniel", "Florian"],
}


def _benachrichtiger(
    uhr: Testuhr,
    modus: AttrappenModus = AttrappenModus.OK,
    frist_s: float = 5.0,
) -> tuple[Benachrichtiger, MailAttrappe]:
    kanal = MailAttrappe("outlook", modus=modus)
    return Benachrichtiger(
        [kanal], pruefe_adressbuch(BUCH, "cd" * 32), frist_s=frist_s, uhr=uhr
    ), kanal


def _sitzung(
    tmp_path: Path,
    *,
    modus: AttrappenModus = AttrappenModus.OK,
    frist_s: float = 5.0,
    betriebsart: Betriebsart = Betriebsart.SIMULATOR,
    drehbuch: tuple[object, ...] = (),
    n: int = 3,
    pausenpunkt_nach: int | None = None,
) -> tuple[Sitzung, Benachrichtiger, MailAttrappe]:
    uhr = Testuhr()
    b, kanal = _benachrichtiger(uhr, modus, frist_s)

    def fabrik(art: Betriebsart) -> Messgeraet:
        return Simulator(
            uhr.monotonic,
            betriebsart=art.value,
            drehbuch=drehbuch,  # type: ignore[arg-type]
            konfiguration=SimulatorKonfiguration(generatoren_an=False),
        )

    wurzel = tmp_path / "daten"
    wurzel.mkdir(parents=True, exist_ok=True)
    basis = tmp_path / "basis.set"
    basis.write_bytes(b"SET")
    s = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=betriebsart,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        konfiguration_info={"pfad": None},
        benachrichtiger=b,
    )
    for i in range(1, n + 1):
        s.einfuegen(
            len(s.warteschlange.eintraege()), Messung(name=f"M{i}", einstellungsdatei=str(basis))
        )
        if pausenpunkt_nach == i:
            s.einfuegen(len(s.warteschlange.eintraege()), Pausenpunkt(text="Umbau"))
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    return s, b, kanal


def _arten(s: Sitzung) -> list[str]:
    return [e.art for e in s.hole_ereignisse()]


def test_drei_messungen_ergeben_vier_nachrichten_an_beide_standardempfaenger(
    tmp_path: Path,
) -> None:
    s, b, kanal = _sitzung(tmp_path)
    s.starte("Nacht")
    s.verarbeite()
    assert b.warte_leer(5)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert [
        (g.empfaenger, g.nachricht.anlass.value, g.nachricht.messungsname) for g in kanal.gesendet
    ] == [
        (e, a, m)
        for a, m in [
            ("messung_fertig", "M1"),
            ("messung_fertig", "M2"),
            ("messung_fertig", "M3"),
            ("durchgang_fertig", None),
        ]
        for e in ("Daniel", "Florian")
    ]
    erste = kanal.gesendet[0].nachricht
    assert erste.durchgang == "Nacht" and erste.text.splitlines()[-1].startswith("Uhrzeit: 2026-")
    for g in kanal.gesendet:  # kein Pfad, keine Messdaten, kein Fehlertext in Betreff und Text
        assert str(tmp_path) not in g.nachricht.betreff + g.nachricht.text
    assert all(z.status is ZustellStatus.UEBERGEBEN for z in b.zustellungen())


def test_zustellergebnisse_kommen_als_sitzungsereignis(tmp_path: Path) -> None:
    s, b, _ = _sitzung(tmp_path, n=1)
    s.starte("T")
    s.verarbeite()
    assert b.warte_leer(5)
    ereignisse = [e for e in s.hole_ereignisse() if e.art == "benachrichtigung_zustellung"]
    assert len(ereignisse) == 4  # (Messung fertig + Durchgang fertig) x 2 Empfänger
    e = ereignisse[0]
    assert "übergeben" in e.text and "zugestellt" not in e.text
    assert e.daten["status"] == "uebergeben" and e.daten["kanal"] == "outlook"
    assert ENDUNG not in str(e.daten) + e.text


def test_ereignisprotokoll_und_messprotokoll_enthalten_keine_adressen(tmp_path: Path) -> None:
    s, b, _ = _sitzung(tmp_path, n=2, pausenpunkt_nach=1)
    s.starte("T")
    s.verarbeite()  # läuft bis zum Pausenpunkt; das Ereignisprotokoll bleibt offen
    assert b.warte_leer(5)
    s.bestaetige()
    s.verarbeite()
    ordner = Path(s.zustandsbild().durchgangsordner or "")
    zeilen = [
        json.loads(z)
        for z in (ordner / "durchgang.ereignisse.jsonl").read_text("utf-8").splitlines()
    ]
    zustellungen = [z for z in zeilen if z["art"] == "benachrichtigung_zustellung"]
    assert zustellungen and {z["status"] for z in zustellungen} == {"uebergeben"}
    assert {z["art"] for z in zeilen} >= {"benachrichtigung", "benachrichtigung_zustellung"}
    protokoll = json.loads((ordner / "2026-11-02_Messergebnis.protokoll.json").read_text("utf-8"))
    assert protokoll["konfiguration"]["benachrichtigung"] == {
        "kanaele": ["outlook"],
        "empfaenger": ["Daniel", "Florian"],
        "adressbuch_sha256": "cd" * 32,
        "frist_s": 5.0,
    }
    for datei in ordner.iterdir():  # in keiner Datei des Durchgangs steht eine Adresse
        if datei.suffix in (".json", ".jsonl", ".txt"):
            assert ENDUNG not in datei.read_text("utf-8"), datei.name
    assert ENDUNG not in str(s.zustandsbild().konfiguration)


def test_trockenlauf_sendet_nichts(tmp_path: Path) -> None:
    s, b, kanal = _sitzung(tmp_path, betriebsart=Betriebsart.TROCKENLAUF)
    s.starte("Trocken")
    s.verarbeite()
    assert b.warte_leer(5)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert kanal.gesendet == () and kanal.aufrufe == 0 and b.zustellungen() == ()
    assert "benachrichtigung" not in _arten(s)


def test_probe_anregung_loest_keine_benachrichtigung_aus(tmp_path: Path) -> None:
    uhr = Testuhr()
    b, kanal = _benachrichtiger(uhr)
    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    sperre = Betriebssperre(tmp_path / "s" / "betrieb.sperre", ART_OBERFLAECHE, "x")
    s = Sitzung(
        geraete_fabrik=lambda art: Simulator(
            uhr.monotonic,
            betriebsart=art.value,
            konfiguration=SimulatorKonfiguration(generatoren_an=False),
        ),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=2.0),
        betriebssperre=sperre,
        probe_laserpruefung=lambda nr: None,
        benachrichtiger=b,
    )
    s.verbinde()
    s.verarbeite()
    s.steuerung.setze_einstellungen({"fft.linien": 800})
    s.verarbeite()
    s.setze_probe_messpunkt(1)
    s.probe_start(AnregungsAuftrag(amplitude_v=1.0))
    s.verarbeite()
    assert s.zustandsbild().probe_aktiv
    s.probe_stopp()
    s.verarbeite()
    assert not s.zustandsbild().probe_aktiv
    assert b.warte_leer(2) and kanal.aufrufe == 0 and b.zustellungen() == ()
    assert "benachrichtigung" not in _arten(s)


def test_haengender_kanal_haelt_den_durchgang_nicht_auf(tmp_path: Path) -> None:
    s, _, kanal = _sitzung(tmp_path, modus=AttrappenModus.HAENGT, frist_s=30.0)
    t0 = time.perf_counter()
    s.starte("T")
    s.verarbeite()
    dauer = time.perf_counter() - t0
    assert dauer < 2.0, dauer  # der Kanal hängt (Frist 30 s), der Durchgang merkt nichts
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert kanal.aufruf_beginn.wait(5)  # der Versand hat begonnen und hängt
    t1 = time.perf_counter()
    rest = s.schliesse_benachrichtigung(0.3)
    assert time.perf_counter() - t1 < 1.0 and rest == 0
    kanal.gib_frei()


def test_zustellfehler_und_zeitlimit_halten_die_messung_nicht_an(tmp_path: Path) -> None:
    for modus in (AttrappenModus.FEHLER, AttrappenModus.HAENGT):
        s, b, kanal = _sitzung(tmp_path / modus.value, modus=modus, frist_s=0.2)
        s.starte("T")
        s.verarbeite()
        assert b.warte_leer(10)
        bild = s.zustandsbild()
        assert bild.ergebnis is DurchgangErgebnis.VOLLSTAENDIG and bild.interner_fehler is None
        assert [e.zustand for e in bild.eintraege] == ["fertig"] * 3
        status = {z.status for z in b.zustellungen()}
        assert status <= {ZustellStatus.FEHLER, ZustellStatus.ZEITLIMIT, ZustellStatus.VERWORFEN}
        assert status and ZustellStatus.UEBERGEBEN not in status
        assert [e for e in s.hole_ereignisse() if e.art == "fehler"] == []
        kanal.gib_frei()


def test_fehler_im_benachrichtiger_stoert_den_geraete_thread_nicht(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s, b, _ = _sitzung(tmp_path)

    def kaputt(*_a: object, **_k: object) -> None:
        raise RuntimeError("melde defekt")

    monkeypatch.setattr(b, "melde", kaputt)
    s.starte("T")
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG


def test_fehler_ohne_haken_meldet_genau_eine_nachricht_je_empfaenger(tmp_path: Path) -> None:
    s, b, kanal = _sitzung(tmp_path, drehbuch=(StartFehler(vorgang=0),), n=2)
    s.starte("T")
    s.verarbeite()
    assert b.warte_leer(5)
    assert [g.nachricht.anlass.value for g in kanal.gesendet] == ["messung_fehlgeschlagen"] * 2
    assert {g.empfaenger for g in kanal.gesendet} == {"Daniel", "Florian"}


def test_empfaengerwahl_gilt_fuer_die_sitzung_und_steht_nur_als_name_im_protokoll(
    tmp_path: Path,
) -> None:
    s, b, kanal = _sitzung(tmp_path, n=1)
    assert s.benachrichtigung_aktiv and s.empfaenger_namen == ("Daniel", "Florian")
    s.waehle_empfaenger("Anna")
    assert list(s.empfaenger_namen) == ["Anna"]
    assert s.zustandsbild().konfiguration["benachrichtigung"]["empfaenger"] == ["Anna"]  # type: ignore[index]
    assert "benachrichtigung_empfaenger" in _arten(s)
    s.starte("T")
    s.verarbeite()
    assert b.warte_leer(5)
    assert {g.empfaenger for g in kanal.gesendet} == {"Anna"}
    with pytest.raises(ValueError, match="Unbekannter Empfänger"):
        s.waehle_empfaenger("Anna", "fremd@example.invalid")
    assert list(s.empfaenger_namen) == ["Anna"]
    s.waehle_standard_empfaenger()
    assert list(s.empfaenger_namen) == ["Daniel", "Florian"]


def test_keine_empfaenger_gewaehlt_sendet_nichts_und_die_testnachricht_meldet_es(
    tmp_path: Path,
) -> None:
    s, b, kanal = _sitzung(tmp_path, n=1)
    s.waehle_keine_empfaenger()
    assert s.empfaenger_namen == ()
    s.starte("T")
    s.verarbeite()
    assert b.warte_leer(5) and kanal.gesendet == ()
    with pytest.raises(ValueError, match="kein Empfänger"):
        s.sende_testnachricht()


def test_testnachricht_liefert_ergebnisse_je_empfaenger(tmp_path: Path) -> None:
    s, _, kanal = _sitzung(tmp_path, n=1)
    ergebnisse = s.sende_testnachricht()
    assert [(z.empfaenger, z.status) for z in ergebnisse] == [
        ("Daniel", ZustellStatus.UEBERGEBEN),
        ("Florian", ZustellStatus.UEBERGEBEN),
    ]
    assert kanal.gesendet[0].nachricht.anlass.value == "test"
    assert s.sende_testnachricht(warte=False) == ()
    assert len(s.zustellungen()) >= 2


def test_ohne_benachrichtiger_ist_alles_aus_und_fehlermeldungen_sind_klar(tmp_path: Path) -> None:
    uhr = Testuhr()
    s = Sitzung(
        geraete_fabrik=lambda art: Simulator(uhr.monotonic, betriebsart=art.value),
        uhr=uhr,
        build_info=GIT,
        konfiguration_info={"pfad": None},
    )
    assert not s.benachrichtigung_aktiv and s.empfaenger_namen == () and s.zustellungen() == ()
    assert s.schliesse_benachrichtigung() == 0
    assert s.zustandsbild().konfiguration == {"pfad": None}  # unverändert, kein Zusatzschlüssel
    for aufruf in (
        lambda: s.waehle_empfaenger("Daniel"),
        s.waehle_standard_empfaenger,
        s.waehle_keine_empfaenger,
        s.sende_testnachricht,
    ):
        with pytest.raises(ValueError, match="email_kanal"):
            aufruf()
