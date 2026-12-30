"""M4b Schritt 4: ``Sitzung`` Zurücklesen, ``.set`` laden und speichern, Dialogstatus."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.eintraege import Messung
from ldv_automation.geraet.schnittstelle import (
    EinstellungenGesperrtFehler,
    GeraeteFehler,
    Messgeraet,
    VerweigertFehler,
)
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung, SpeichernAmGeraetGescheitert

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")


def _sitzung(
    tmp_path: Path,
    *,
    verbinden: bool = True,
    wurzel: bool = True,
    betriebsart: Betriebsart = Betriebsart.SIMULATOR,
    **sim: object,
) -> tuple[Sitzung, list[Simulator]]:
    uhr = Testuhr()
    erzeugt: list[Simulator] = []

    def fabrik(art: Betriebsart) -> Messgeraet:
        geraet = Simulator(uhr.monotonic, betriebsart=art.value, **sim)  # type: ignore[arg-type]
        erzeugt.append(geraet)
        return geraet

    ordner = tmp_path / "daten"
    ordner.mkdir(exist_ok=True)
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=betriebsart,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=ordner if wurzel else None,
    )
    sitzung.verarbeite()
    if verbinden:
        sitzung.verbinde()
        sitzung.verarbeite()
    return sitzung, erzeugt


def _set(tmp_path: Path, name: str = "basis.set") -> Path:
    pfad = tmp_path / name
    pfad.write_bytes(b"SET")
    return pfad


def test_lesen_und_ergebnis(tmp_path: Path) -> None:
    sitzung, _ = _sitzung(tmp_path)
    n1 = sitzung.lies_geraete_einstellungen()
    n2 = sitzung.lies_geraete_einstellungen()
    assert n2 > n1
    sitzung.verarbeite()
    lesung = sitzung.einstellungs_lesung()
    assert lesung is not None and lesung.anfrage == n2 and lesung.ok and lesung.werte
    assert [e for e in sitzung.hole_ereignisse() if e.art == "einstellungslesung"]


def test_lesen_ohne_verbindung_und_im_durchgang_wirft_value_error(tmp_path: Path) -> None:
    sitzung, erzeugt = _sitzung(tmp_path, verbinden=False)
    with pytest.raises(ValueError, match="nicht mit dem Gerät verbunden"):
        sitzung.lies_geraete_einstellungen()
    with pytest.raises(ValueError, match="nicht mit dem Gerät verbunden"):
        sitzung.lade_set_datei(_set(tmp_path))
    with pytest.raises(ValueError, match="nicht mit dem Gerät verbunden"):
        sitzung.speichere_set_datei(tmp_path / "daten" / "x.set")
    assert not [n for n, _ in erzeugt[0].aufrufe]  # nichts am Gerät


def test_im_laufenden_durchgang_wirft_value_error(tmp_path: Path) -> None:
    sitzung, _ = _sitzung(tmp_path)
    sitzung.einfuegen(0, Messung(name="M1", einstellungsdatei=str(_set(tmp_path))))
    sitzung.starte("a")
    sitzung.steuerung.schritt()
    assert sitzung.steuerung.zustand is DurchgangZustand.LAEUFT
    for aufruf in (
        lambda: sitzung.lies_geraete_einstellungen(),
        lambda: sitzung.lade_set_datei(_set(tmp_path)),
        lambda: sitzung.speichere_set_datei(tmp_path / "daten" / "x.set"),
    ):
        with pytest.raises(ValueError, match="nicht möglich"):
            aufruf()


@pytest.mark.parametrize(
    ("name", "meldung"),
    [("", "kein Pfad"), ("datei.txt", "Endung .set"), ("fehlt.set", "existiert nicht")],
)
def test_lade_set_pfadpruefungen(tmp_path: Path, name: str, meldung: str) -> None:
    sitzung, erzeugt = _sitzung(tmp_path)
    vorher = len(erzeugt[0].aufrufe)
    pfad = Path(name) if not name else tmp_path / name
    if name == "datei.txt":
        pfad.write_bytes(b"x")
    with pytest.raises(ValueError, match=meldung):
        sitzung.lade_set_datei(pfad)
    assert len(erzeugt[0].aufrufe) == vorher


def test_lade_set_normalfall(tmp_path: Path) -> None:
    sitzung, erzeugt = _sitzung(tmp_path)
    nr = sitzung.lade_set_datei(_set(tmp_path))
    sitzung.verarbeite()
    lesung = sitzung.einstellungs_lesung()
    assert lesung is not None and lesung.anfrage == nr and lesung.ok
    assert "Messpunkte" in (lesung.meldung or "")
    assert "lade_einstellungen" in [n for n, _ in erzeugt[0].aufrufe]


def test_lade_set_bei_fremder_messung_nichts_geladen(tmp_path: Path) -> None:
    sitzung, erzeugt = _sitzung(tmp_path, konfiguration=SimulatorKonfiguration(fremde_messung=True))
    sitzung.lade_set_datei(_set(tmp_path))
    sitzung.verarbeite()
    lesung = sitzung.einstellungs_lesung()
    assert lesung is not None and not lesung.ok and "nicht gestoppt" in (lesung.meldung or "")
    assert "lade_einstellungen" not in [n for n, _ in erzeugt[0].aufrufe]


# --- Speichern ------------------------------------------------------------------------------


def test_speichern_normalfall_ohne_thread(tmp_path: Path) -> None:
    sitzung, _ = _sitzung(tmp_path)
    ziel = tmp_path / "daten" / "stand.set"
    sitzung.speichere_set_datei(ziel)
    assert ziel.is_file()


def test_speichern_mit_geraete_thread(tmp_path: Path) -> None:
    sitzung, _ = _sitzung(tmp_path)
    sitzung.starte_threads()
    try:
        ziel = tmp_path / "daten" / "thread.set"
        sitzung.speichere_set_datei(ziel)
        assert ziel.is_file()
        assert threading.active_count() >= 2
    finally:
        assert sitzung.beende_threads()


@pytest.mark.parametrize(
    ("fall", "meldung"),
    [
        ("ueberschreiben", "Überschreiben nicht unterstützt"),
        ("leer", "kein Pfad"),
        ("endung", "Endung .set"),
        ("vorhanden", "existiert bereits"),
        ("ausserhalb", "nicht unter dem Messdaten-Wurzelordner"),
        ("relativ", "nicht unter dem Messdaten-Wurzelordner"),
    ],
)
def test_speichern_pfadregeln(tmp_path: Path, fall: str, meldung: str) -> None:
    sitzung, erzeugt = _sitzung(tmp_path)
    wurzel = tmp_path / "daten"
    ziel = wurzel / "stand.set"
    ueber = False
    if fall == "ueberschreiben":
        ueber = True
    elif fall == "leer":
        ziel = Path("")
    elif fall == "endung":
        ziel = wurzel / "stand.txt"
    elif fall == "vorhanden":
        ziel.write_bytes(b"alt")
    elif fall == "ausserhalb":
        ziel = tmp_path / "anderswo.set"
    else:
        ziel = Path("stand.set")
    with pytest.raises(ValueError, match=meldung):
        sitzung.speichere_set_datei(ziel, ueberschreiben=ueber)
    assert "speichere_einstellungen" not in [n for n, _ in erzeugt[0].aufrufe]
    if fall == "vorhanden":
        assert ziel.read_bytes() == b"alt"


def test_speichern_ohne_wurzel(tmp_path: Path) -> None:
    sitzung, _ = _sitzung(tmp_path, wurzel=False)
    with pytest.raises(ValueError, match="kein Messdaten-Wurzelordner"):
        sitzung.speichere_set_datei(tmp_path / "x.set")


def test_speichern_bei_fremder_messung_value_error(tmp_path: Path) -> None:
    sitzung, erzeugt = _sitzung(tmp_path, konfiguration=SimulatorKonfiguration(fremde_messung=True))
    ziel = tmp_path / "daten" / "x.set"
    with pytest.raises(ValueError, match="nicht gestoppt") as info:
        sitzung.speichere_set_datei(ziel)
    # PSV wurde nicht nach dem Speichern gefragt (A7): kein Fehler „am Gerät“
    assert not isinstance(info.value, SpeichernAmGeraetGescheitert)
    assert not ziel.exists()
    assert "speichere_einstellungen" not in [n for n, _ in erzeugt[0].aufrufe]


def test_speichern_in_nur_lesen_value_error_mit_grund(tmp_path: Path) -> None:
    sitzung, _ = _sitzung(tmp_path, betriebsart=Betriebsart.NUR_LESEN)
    ziel = tmp_path / "daten" / "x.set"
    with pytest.raises(ValueError, match=r"verboten|verweigert"):
        sitzung.speichere_set_datei(ziel)
    assert not ziel.exists()


def test_speichern_wartefrist_ohne_antwort_des_threads(tmp_path: Path) -> None:
    """Läuft ein Thread, der nichts abarbeitet, endet das Warten mit ValueError (nichts läuft)."""
    sitzung, erzeugt = _sitzung(tmp_path)
    # Frist verkürzen: Steuerungskonfiguration ist unveränderlich, deshalb Thread-Zustand
    # vortäuschen und die Frist über die Konfiguration der Sitzung setzen.
    from ldv_automation.ablauf.steuerung import AblaufKonfiguration

    sitzung.steuerung._konf = AblaufKonfiguration(aufruf_grenze_s=0.05)
    sitzung.steuerung._thread = threading.Thread(target=threading.Event().wait, daemon=True)
    sitzung.steuerung._thread.start()  # lebt, verarbeitet aber keine Befehle
    ziel = tmp_path / "daten" / "x.set"
    with pytest.raises(ValueError, match=r"keine Antwort des Geräte-Threads.*nichts gespeichert"):
        sitzung.speichere_set_datei(ziel)
    # das Future wurde abgebrochen: auch ein späterer Takt speichert nichts
    sitzung.steuerung._thread = None
    sitzung.verarbeite()
    assert not ziel.exists()
    assert "speichere_einstellungen" not in [n for n, _ in erzeugt[0].aufrufe]


# --- Dialogstatus ---------------------------------------------------------------------------


def test_dialogstatus_ueber_die_sitzung(tmp_path: Path) -> None:
    sitzung, erzeugt = _sitzung(tmp_path)
    assert sitzung.psv_einstellungsdialog_offen() is None
    erzeugt[0].dialog_offen = True
    sitzung.setze_geraete_einstellungen({"fft.linien": 800})
    sitzung.verarbeite()
    assert sitzung.psv_einstellungsdialog_offen() is True
    erzeugt[0].dialog_offen = False
    sitzung.lies_geraete_einstellungen()
    sitzung.verarbeite()
    assert sitzung.psv_einstellungsdialog_offen() is True  # Lesen ändert den Status nicht
    sitzung.setze_geraete_einstellungen({"fft.linien": 800})
    sitzung.verarbeite()
    assert sitzung.psv_einstellungsdialog_offen() is False
    sitzung.trenne()
    sitzung.verarbeite()
    assert sitzung.psv_einstellungsdialog_offen() is None


@pytest.mark.parametrize(
    ("fehler", "am_geraet"),
    [
        (EinstellungenGesperrtFehler("Einstellungen gesperrt"), True),
        (GeraeteFehler("Schreibfehler", methode="Settings.Save"), True),
        (VerweigertFehler("Datei existiert bereits"), False),  # Richtlinie: PSV nie gefragt
    ],
)
def test_speicherfehler_sagt_ob_psv_erreicht_wurde(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fehler: GeraeteFehler, am_geraet: bool
) -> None:
    sitzung, erzeugt = _sitzung(tmp_path)

    def scheitert(pfad: str) -> None:
        raise fehler

    monkeypatch.setattr(erzeugt[0], "speichere_einstellungen", scheitert)
    with pytest.raises(ValueError, match="Speichern fehlgeschlagen") as info:
        sitzung.speichere_set_datei(tmp_path / "daten" / "x.set")
    assert isinstance(info.value, SpeichernAmGeraetGescheitert) is am_geraet


def test_speichern_symlink_und_traversal_unter_der_wurzel(tmp_path: Path) -> None:
    sitzung, erzeugt = _sitzung(tmp_path)
    wurzel = tmp_path / "daten"
    draussen = tmp_path / "anderswo"
    draussen.mkdir()
    try:
        (wurzel / "link").symlink_to(draussen, target_is_directory=True)
        (wurzel / "haengend.set").symlink_to(draussen / "ziel.set")  # Ziel existiert nicht
    except OSError:
        pytest.skip("Symlinks nicht verfügbar")
    faelle = [
        wurzel / "link" / "x.set",  # Ordner-Symlink nach außen
        wurzel / ".." / "anderswo" / "x.set",  # Traversal
        wurzel / "haengend.set",  # hängender Datei-Symlink nach außen
    ]
    for ziel in faelle:
        with pytest.raises(ValueError, match="nicht unter dem Messdaten-Wurzelordner"):
            sitzung.speichere_set_datei(ziel)
    assert not list(draussen.iterdir())
    assert "speichere_einstellungen" not in [n for n, _ in erzeugt[0].aufrufe]


def test_speichern_interner_fehler_wartet_nicht_die_volle_frist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sitzung, _ = _sitzung(tmp_path)
    sitzung.starte_threads()
    try:

        def kaputt(pfad: str) -> str | None:
            raise RuntimeError("Test: interner Fehler")

        monkeypatch.setattr(sitzung.steuerung, "_speichere_set_fehler", kaputt)
        beginn = time.monotonic()
        with pytest.raises(ValueError, match="interner Fehler"):
            sitzung.speichere_set_datei(tmp_path / "daten" / "x.set")
        assert time.monotonic() - beginn < 10.0  # Frist wäre 60 s
    finally:
        sitzung.beende_threads()
