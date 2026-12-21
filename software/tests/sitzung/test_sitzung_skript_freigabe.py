"""A5-1 (R-081, ADR-042): Skript-Freigabe in Sitzung und Steuerung gegen den Simulator.

Der Simulator steht hier für die echte PSV in der Betriebsart ``MESSEN``; es gibt keinen
Testschalter im Produktionscode. Nichts davon ist am Gerät bestätigt.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from ldv_automation.ablauf.freigabe import (
    MAX_WIEDERHOLUNGEN_SKRIPT,
    FreigabeAbgelehnt,
    FreigabeNachweis,
    SkriptFreigabe,
    messung_definition,
)
from ldv_automation.ablauf.probe import ProbeHaken
from ldv_automation.ablauf.steuerung import (
    DurchgangErgebnis,
    DurchgangsAuftrag,
    DurchgangZustand,
    Fehlerentscheidung,
)
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.benachrichtigung import (
    AttrappenModus,
    Benachrichtiger,
    MailAttrappe,
    ZustellStatus,
    pruefe_adressbuch,
)
from ldv_automation.domaene.eintraege import Messung
from ldv_automation.geraet.schnittstelle import (
    EinstellungsStand,
    GeraeteFehler,
    Messgeraet,
    ZeitlimitFehler,
)
from ldv_automation.geraet.simulator import (
    KeineDatei,
    Simulator,
    SimulatorKonfiguration,
    StartFehler,
)
from ldv_automation.protokoll.ablage import in_messreihenfolge
from ldv_automation.protokoll.messprotokoll import QUELLE_SKRIPT
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

SAUBER = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=False, quelle="test")
SKRIPT = {"pfad": "x.py", "sha256": "0" * 64, "grund": None}
FREIGABE = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft (Test)")


class Fabrik:
    def __init__(self, uhr: Testuhr, **sim: object) -> None:
        self.uhr = uhr
        self.sim = sim
        self.erzeugt: list[Simulator] = []

    def __call__(self, art: Betriebsart) -> Messgeraet:
        geraet = Simulator(self.uhr.monotonic, betriebsart=art.value, **self.sim)  # type: ignore[arg-type]
        self.erzeugt.append(geraet)
        return geraet

    def messen_aufrufe(self) -> list[str]:
        """Aufrufe des zuletzt erzeugten Geräts (das der Betriebsart MESSEN)."""
        return list(self.erzeugt[-1].aufgerufene_methoden())


def _set(tmp_path: Path) -> str:
    pfad = tmp_path / "basis.set"
    pfad.write_bytes(b"SET")
    return str(pfad)


def _sitzung(
    tmp_path: Path,
    *,
    build: BuildInfo = SAUBER,
    skriptbetrieb: bool = True,
    benachrichtiger: Benachrichtiger | None = None,
    **sim: object,
) -> tuple[Sitzung, Fabrik]:
    """Sitzung in TROCKENLAUF, verbunden, mit einer Messung (noch kein Trockenlauf)."""
    uhr = Testuhr()
    fabrik = Fabrik(uhr, **sim)
    wurzel = tmp_path / "daten"
    wurzel.mkdir(exist_ok=True)
    s = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=Betriebsart.TROCKENLAUF,
        uhr=uhr,
        build_info=build,
        messdaten_wurzel=wurzel,
        betriebssperre=Betriebssperre(tmp_path / "s" / "betrieb.sperre", ART_SKRIPT, "test.py"),
        benachrichtiger=benachrichtiger,
    )
    if skriptbetrieb:
        s.aktiviere_skriptbetrieb()
    s.verbinde()
    s.verarbeite()
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=_set(tmp_path), zeitlimit_s=60.0))
    return s, fabrik


def _trockenlauf(s: Sitzung) -> None:
    s.starte("trocken", messen_bestaetigt=False, quelle=QUELLE_SKRIPT, skript=SKRIPT)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    s.quittiere()
    s.verarbeite()
    s.zuruecksetzen()  # die Messung wartet wieder; der Trockenlauf bleibt an sie gebunden


def _auf_messen(s: Sitzung) -> None:
    """Wie die Hülle: Betriebsart wechseln und neu verbinden, Betriebssperre gehalten."""
    with s.sperre_gehalten():
        s.setze_betriebsart(Betriebsart.MESSEN)
        s.verarbeite()
        s.verbinde()
        s.verarbeite()
    assert s.betriebsart is Betriebsart.MESSEN and s.zustandsbild().verbunden


def _bereit(tmp_path: Path, *, trocken: bool = True, **kwargs: object) -> tuple[Sitzung, Fabrik]:
    """Trockenlauf gelaufen (``trocken=False``: nicht), Freigabe erteilt, MESSEN verbunden."""
    s, fabrik = _sitzung(tmp_path, **kwargs)  # type: ignore[arg-type]
    if trocken:
        _trockenlauf(s)
    s.erteile_skript_freigabe(FREIGABE)
    _auf_messen(s)
    return s, fabrik


def _starte_messen(s: Sitzung, name: str = "echt") -> None:
    s.starte(name, messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)
    s.verarbeite()


def _ereignisse(s: Sitzung) -> list[tuple[str, str]]:
    return [(e.art, e.text) for e in s.hole_ereignisse()]


def _protokolle(s: Sitzung) -> list[dict[str, object]]:
    ordner = s.zustandsbild().durchgangsordner
    assert ordner is not None
    protokolle, _ = in_messreihenfolge(Path(ordner))
    return [json.loads(Path(p).read_text(encoding="utf-8")) for p in protokolle]


# --- Gegenproben: jeder Weg nach MESSEN braucht die Freigabe -----------------------------------


def test_betriebsart_messen_ohne_freigabe_scheitert(tmp_path: Path) -> None:
    s, fabrik = _sitzung(tmp_path)
    _trockenlauf(s)
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.setze_betriebsart(Betriebsart.MESSEN)
    assert s.betriebsart is Betriebsart.TROCKENLAUF
    assert len(fabrik.erzeugt) == 1  # kein Gerätewechsel


def test_start_in_messen_ohne_freigabe_scheitert_ohne_scan(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    s.verwerfe_skript_freigabe("Test")
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.starte("echt", messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)
    s.verarbeite()
    aufrufe = fabrik.messen_aufrufe()
    assert "starte_scan" not in aufrufe and "setze_messfreigabe" not in aufrufe
    assert s.zustandsbild().durchgang is DurchgangZustand.BEREIT


def test_skriptbetrieb_lehnt_start_mit_quelle_oberflaeche_ab(tmp_path: Path) -> None:
    """Der Umweg über die Quelle ``oberflaeche`` umgeht die Freigabe im Skriptbetrieb nicht."""
    s, fabrik = _bereit(tmp_path)
    with pytest.raises(ValueError, match="nur mit quelle='skript'"):
        s.starte("echt", messen_bestaetigt=True)
    s.verarbeite()
    assert "starte_scan" not in fabrik.messen_aufrufe()


def test_start_mit_quelle_skript_braucht_freigabe_auch_ohne_skriptbetrieb(
    tmp_path: Path,
) -> None:
    """Auch eine Sitzung ohne Hülle verlangt für ``quelle='skript'`` in MESSEN die Freigabe."""
    s, _ = _sitzung(tmp_path, skriptbetrieb=False)
    _trockenlauf(s)
    _auf_messen(s)  # ohne Skriptbetrieb wie die Oberfläche (Bedingungen, keine Freigabe)
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.starte("echt", messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)


def test_oberflaechenweg_bleibt_unveraendert(tmp_path: Path) -> None:
    """Ohne Skriptbetrieb gilt der alte Weg: Bestätigung statt Freigabe, kein git-Zwang."""
    schmutzig = replace(SAUBER, git_dirty=True)
    s, fabrik = _sitzung(tmp_path, skriptbetrieb=False, build=schmutzig)
    _trockenlauf(s)
    _auf_messen(s)
    s.starte("echt", messen_bestaetigt=True)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert "starte_scan" in fabrik.messen_aufrufe()
    assert "skript_freigabe" not in _protokolle(s)[0]  # nur der Skriptweg schreibt das Feld


# --- Freischaltbedingungen (Sitzungsseite) --------------------------------------------------


@pytest.mark.parametrize("dirty", [True, None])
def test_git_dirty_true_und_none_sperren_den_skriptweg_nicht(
    tmp_path: Path, dirty: bool | None
) -> None:
    """SPERR-UMB-1 (S-04): Unbekannter oder geänderter Git-Stand ist nur ein Protokollhinweis."""
    s, fabrik = _bereit(tmp_path, build=replace(SAUBER, git_dirty=dirty))
    assert all(v.erfuellt for v in s.skript_voraussetzungen())
    assert not {"git_hash", "git_sauber"} & {v.name for v in s.skript_voraussetzungen()}
    _starte_messen(s)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert "starte_scan" in fabrik.messen_aufrufe()
    protokoll = _protokolle(s)[0]
    assert protokoll["git_dirty"] is dirty
    hinweise = " ".join(str(x) for x in protokoll["einschraenkungen"])  # type: ignore[attr-defined]
    assert "git_dirty" in hinweise


def test_git_hash_unbekannt_sperrt_den_skriptweg_nicht(tmp_path: Path) -> None:
    unbekannt = BuildInfo(
        paket_version="0.2.0", git_hash=None, git_dirty=None, quelle="keine", grund="kein Git"
    )
    s, _ = _bereit(tmp_path, build=unbekannt)
    _starte_messen(s)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    protokoll = _protokolle(s)[0]
    assert protokoll["git_hash"] is None and protokoll["git_hash_grund"] == "kein Git"


def test_git_dirty_false_ist_frei(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    _trockenlauf(s)
    s.erteile_skript_freigabe(FREIGABE)
    assert all(v.erfuellt for v in s.skript_voraussetzungen())


def test_ohne_trockenlauf_messen_mit_freigabe_moeglich(tmp_path: Path) -> None:
    """SPERR-UMB-1 (S-06): Der Trockenlauf der ersten Messung ist keine Pflicht mehr."""
    s, fabrik = _bereit(tmp_path, trocken=False)
    assert all(v.erfuellt for v in s.skript_voraussetzungen())
    assert "trockenlauf" not in {v.name for v in s.skript_voraussetzungen()}
    _starte_messen(s)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert "starte_scan" in fabrik.messen_aufrufe()
    feld = _protokolle(s)[0]["skript_freigabe"]
    assert feld["trockenlauf_durchgang_id"] is None  # type: ignore[index]


def test_ohne_trockenlauf_bleibt_die_freigabe_pflicht(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.setze_betriebsart(Betriebsart.MESSEN)


def test_betriebssperre_nicht_gehalten_sperrt(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    _trockenlauf(s)
    s.erteile_skript_freigabe(FREIGABE)
    assert s.gib_sperre_frei()
    sperre_offen = {v.name for v in s.skript_voraussetzungen() if not v.erfuellt}
    assert sperre_offen == {"betriebssperre"}


def test_freigabe_braucht_messung_und_ruhe(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    s.entfernen(s.warteschlange.eintraege()[0].id)
    with pytest.raises(ValueError, match="keine Messung"):
        s.erteile_skript_freigabe(FREIGABE)
    with pytest.raises(ValueError, match="SkriptFreigabe"):
        s.erteile_skript_freigabe(object())  # type: ignore[arg-type]


# --- Freigabe erlischt -----------------------------------------------------------------------


def test_freigabe_gilt_nur_einen_durchgang(tmp_path: Path) -> None:
    s, _ = _bereit(tmp_path)
    _starte_messen(s)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    s.quittiere()
    s.verarbeite()
    s.zuruecksetzen()  # neue Messreihe, Trockenlauf gilt weiter
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.starte("zweiter", messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)


def test_freigabe_wird_beim_start_verbraucht(tmp_path: Path) -> None:
    s, _ = _bereit(tmp_path)
    s.einfuegen(1, Messung(name="M2", einstellungsdatei=_set(tmp_path), zeitlimit_s=60.0))
    _starte_messen(s)
    s.quittiere()
    s.verarbeite()
    # M2 war schon Teil des Durchgangs; eine zweite Runde braucht eine neue Freigabe.
    s.zuruecksetzen()
    assert not [v for v in s.skript_voraussetzungen() if v.name == "freigabe" and v.erfuellt]


def test_freigabe_erlischt_beim_zuruecksetzen(tmp_path: Path) -> None:
    s, _ = _bereit(tmp_path)
    s.zuruecksetzen()
    assert any(a == "skript_freigabe_erloschen" for a, _ in _ereignisse(s))
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.starte("echt", messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)


def test_freigabe_erlischt_beim_laden_der_warteschlange(tmp_path: Path) -> None:
    s, _ = _bereit(tmp_path)
    datei = tmp_path / "ws.warteschlange.json"
    s.speichere_warteschlange(datei)
    s.lade_warteschlange(datei)
    with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
        s.starte("echt", messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)


def test_freigabe_erlischt_bei_aenderung_der_ersten_messung(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    erste = s.warteschlange.eintraege()[0]
    s.bearbeiten(erste.id, name="M1 geändert")
    assert any(a == "skript_freigabe_erloschen" for a, _ in _ereignisse(s))
    with pytest.raises(FreigabeAbgelehnt):
        s.starte("echt", messen_bestaetigt=True, quelle=QUELLE_SKRIPT, skript=SKRIPT)
    assert "starte_scan" not in fabrik.messen_aufrufe()


def test_aenderung_einer_spaeteren_messung_laesst_die_freigabe_bestehen(tmp_path: Path) -> None:
    """N6: Die Warteschlange bleibt änderbar; nur die erste Messung ist gebunden."""
    s, _ = _sitzung(tmp_path)
    s.einfuegen(1, Messung(name="M2", einstellungsdatei=_set(tmp_path), zeitlimit_s=60.0))
    _trockenlauf(s)
    s.erteile_skript_freigabe(FREIGABE)
    zweite = s.warteschlange.eintraege()[1]
    s.bearbeiten(zweite.id, name="M2 geändert")
    assert all(v.erfuellt for v in s.skript_voraussetzungen())


# --- Zweitprüfung im Geräte-Thread (Steuerung) --------------------------------------------------


def _auftrag(nachweis: FreigabeNachweis | None, tmp_path: Path, **kw: object) -> DurchgangsAuftrag:
    args: dict[str, object] = {
        "name": "direkt",
        "messdaten_wurzel": tmp_path / "daten",
        "betriebsart": "messen",
        "trockenlauf": False,
        "messfreigabe": True,
        "messen_bestaetigt": True,
        "quelle": QUELLE_SKRIPT,
        "skript": SKRIPT,
        "skript_freigabe": nachweis,
    }
    args.update(kw)
    return DurchgangsAuftrag(**args)  # type: ignore[arg-type]


def _nachweis(s: Sitzung) -> FreigabeNachweis:
    erste = s.warteschlange.eintraege()[0]
    assert isinstance(erste, Messung)
    return FreigabeNachweis(
        freigabe=FREIGABE,
        erste_messung=messung_definition(erste),
        erste_messung_id=str(erste.id),
        messreihe_sha256="1" * 64,
        erteilt="2026-12-16T10:00:00+01:00",
    )


def _verworfen(s: Sitzung) -> list[str]:
    return [t for a, t in _ereignisse(s) if a == "befehl_verworfen"]


def test_steuerung_verwirft_skriptstart_in_messen_ohne_freigabe(tmp_path: Path) -> None:
    """Zweite Linie: Wer ``Sitzung`` umgeht und die Steuerung direkt ruft, scheitert ebenso."""
    s, fabrik = _bereit(tmp_path)
    s.verwerfe_skript_freigabe("Test")
    s.steuerung.starte(_auftrag(None, tmp_path))
    s.verarbeite()
    assert any("Keine gültige Skript-Freigabe" in t for t in _verworfen(s))
    aufrufe = fabrik.messen_aufrufe()
    assert "starte_scan" not in aufrufe and "setze_messfreigabe" not in aufrufe
    assert s.zustandsbild().durchgang is DurchgangZustand.BEREIT


@pytest.mark.parametrize("dirty", [True, None])
def test_steuerung_zweitpruefung_git_dirty_sperrt_nicht(tmp_path: Path, dirty: bool | None) -> None:
    s, fabrik = _bereit(tmp_path)
    nachweis = _nachweis(s)
    s.steuerung._build = replace(SAUBER, git_dirty=dirty)  # Stand ändert sich nach der Prüfung
    s.steuerung.starte(_auftrag(nachweis, tmp_path))
    s.verarbeite()
    assert not _verworfen(s)
    assert "starte_scan" in fabrik.messen_aufrufe()


def test_steuerung_zweitpruefung_erste_messung_geaendert(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    nachweis = _nachweis(s)
    erste = s.warteschlange.eintraege()[0]
    s.warteschlange.bearbeiten(erste.id, name="heimlich geändert")  # Sitzung merkt es nicht
    s.steuerung.starte(_auftrag(nachweis, tmp_path))
    s.verarbeite()
    assert any("erste Messung" in t.lower() or "Erste Messung" in t for t in _verworfen(s))
    assert "starte_scan" not in fabrik.messen_aufrufe()


def test_steuerung_zweitpruefung_ohne_betriebssperre(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    nachweis = _nachweis(s)
    # Die Sperre ist nach der Prüfung der Sitzung nicht mehr nachweisbar gehalten.
    s.steuerung._probe_haken = ProbeHaken(sperre_gehalten=lambda: False)
    s.steuerung.starte(_auftrag(nachweis, tmp_path))
    s.verarbeite()
    assert any("Betriebssperre" in t for t in _verworfen(s))
    assert "starte_scan" not in fabrik.messen_aufrufe()


def test_steuerung_zweitpruefung_ohne_trockenlauf_sperrt_nicht(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    nachweis = _nachweis(s)
    s.steuerung.verwerfe_trockenlauf()
    s.steuerung.starte(_auftrag(nachweis, tmp_path))
    s.verarbeite()
    assert not _verworfen(s)
    assert "starte_scan" in fabrik.messen_aufrufe()


def test_steuerung_zweitpruefung_wurzel_nicht_vorhanden(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    nachweis = _nachweis(s)
    s.steuerung.starte(_auftrag(nachweis, tmp_path, messdaten_wurzel=tmp_path / "gibt_es_nicht"))
    s.verarbeite()
    assert any("Messdaten-Wurzel" in t for t in _verworfen(s))
    assert "starte_scan" not in fabrik.messen_aufrufe()


def test_steuerung_nimmt_gueltigen_nachweis_an(tmp_path: Path) -> None:
    """Positivprobe: Mit allen Bedingungen und Nachweis läuft der Durchgang."""
    s, fabrik = _bereit(tmp_path)
    s.steuerung.starte(_auftrag(_nachweis(s), tmp_path))
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert "starte_scan" in fabrik.messen_aufrufe()


def test_nachweis_ausserhalb_messen_wird_verworfen(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    _trockenlauf(s)
    nachweis = _nachweis(s)
    s.steuerung.starte(_auftrag(nachweis, tmp_path, betriebsart="trockenlauf", trockenlauf=True))
    s.verarbeite()
    assert any("nur in der Betriebsart messen" in t for t in _verworfen(s))


def test_auftrag_mit_nachweis_braucht_quelle_skript(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    with pytest.raises(ValueError, match="Quelle 'skript'"):
        DurchgangsAuftrag(
            name="x",
            messdaten_wurzel=tmp_path,
            betriebsart="messen",
            trockenlauf=False,
            messfreigabe=True,
            skript_freigabe=_nachweis(s),
        )


# --- Generator: fail-closed vor jedem Scan -------------------------------------------------------


def _scan_zaehler(f: Fabrik) -> int:
    return f.messen_aufrufe().count("starte_scan")


@pytest.mark.parametrize(
    "konfig",
    [
        SimulatorKonfiguration(generator_aktiv=True),
        SimulatorKonfiguration(generator_aktiv=None),
        SimulatorKonfiguration(generator_aktiv=False, generatoren_an=True),
    ],
    ids=["aktiv", "unbekannt", "generatoren_an"],
)
def test_generator_aktiv_oder_unbekannt_verweigert_den_scan(
    tmp_path: Path, konfig: SimulatorKonfiguration
) -> None:
    s, fabrik = _bereit(tmp_path, konfiguration=konfig)
    _starte_messen(s)
    bild = s.zustandsbild()
    assert bild.durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert bild.eintraege[0].fehlerart == "verweigert"
    assert "Generator" in (bild.eintraege[0].fehlertext or "")
    assert _scan_zaehler(fabrik) == 0
    # Auch eine Wiederholung darf an dieser Sperre nicht vorbei: Abbruch statt Wiederholen.
    s.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _scan_zaehler(fabrik) == 0
    arten = [a for a, _ in _ereignisse(s)]
    assert "fehlerentscheidung_abgelehnt" in arten


def test_generator_aus_erlaubt_den_scan_und_protokolliert_die_freigabe(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path, konfiguration=SimulatorKonfiguration(generator_aktiv=False))
    _starte_messen(s)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _scan_zaehler(fabrik) == 1
    feld = _protokolle(s)[0]["skript_freigabe"]
    assert isinstance(feld, dict)
    assert feld["aufbau_geprueft"] is True
    assert feld["bemerkung"] == "Aufbau geprüft (Test)"
    assert feld["git_hash"] == "d" * 40 and feld["git_dirty"] is False
    assert feld["wiederholungen_max_je_messung"] == MAX_WIEDERHOLUNGEN_SKRIPT
    assert feld["trockenlauf_durchgang_id"] is not None
    assert {"messreihe_sha256", "erste_messung_id", "erteilt", "durchgang_start"} <= set(feld)
    protokoll = _protokolle(s)[0]
    assert protokoll["quelle"] == "skript" and protokoll["schema_version"] == 4


def test_generator_pruefung_gilt_auch_fuer_spaeter_geaenderte_messungen(tmp_path: Path) -> None:
    """Jede Messung läuft durch die Prüfung, auch eine nach der Freigabe eingefügte."""
    s, fabrik = _bereit(tmp_path)
    s.einfuegen(1, Messung(name="M2", einstellungsdatei=_set(tmp_path), zeitlimit_s=60.0))
    _starte_messen(s)
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _scan_zaehler(fabrik) == 2


def test_generator_nicht_lesbar_verweigert_den_scan(tmp_path: Path) -> None:
    """Liest der zweite Stand fehlerhaft, bleibt der Scan verweigert (fail-closed)."""
    s, fabrik = _bereit(tmp_path)
    geraet = fabrik.erzeugt[-1]
    original = geraet.lies_einstellungsstand
    aufrufe = {"n": 0}

    def lesen() -> EinstellungsStand:
        aufrufe["n"] += 1
        if aufrufe["n"] >= 2:  # der erste Stand gehört zur Messung, der zweite zur Generatorprüfung
            raise GeraeteFehler("Simulator: Lesen nicht möglich")
        return original()

    geraet.lies_einstellungsstand = lesen  # type: ignore[method-assign]
    _starte_messen(s)
    bild = s.zustandsbild()
    assert bild.eintraege[0].fehlerart == "verweigert"
    assert "nicht lesbar" in (bild.eintraege[0].fehlertext or "")
    assert _scan_zaehler(fabrik) == 0


def test_generator_pruefung_haengt_ist_geraet_unklar_nicht_freigabe(tmp_path: Path) -> None:
    """Ein Hänger beim Lesen des Generatorstands gilt wie jeder Hänger (Gerät unklar)."""
    s, fabrik = _bereit(tmp_path)
    geraet = fabrik.erzeugt[-1]
    original = geraet.lies_einstellungsstand
    aufrufe = {"n": 0}

    def lesen() -> EinstellungsStand:
        aufrufe["n"] += 1
        if aufrufe["n"] >= 2:
            raise ZeitlimitFehler("Simulator: Lesen hängt", methode="lies_einstellungsstand")
        return original()

    geraet.lies_einstellungsstand = lesen  # type: ignore[method-assign]
    _starte_messen(s)
    assert s.zustandsbild().durchgang is DurchgangZustand.GERAET_UNKLAR
    assert _scan_zaehler(fabrik) == 0


def test_steuerung_zweitpruefung_fehlerhafte_sperrpruefung_sperrt(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path)
    nachweis = _nachweis(s)

    def kaputt() -> bool:
        raise RuntimeError("Sperrprüfung defekt")

    s.steuerung._probe_haken = ProbeHaken(sperre_gehalten=kaputt)
    s.steuerung.starte(_auftrag(nachweis, tmp_path))
    s.verarbeite()
    assert any("Betriebssperre" in t for t in _verworfen(s))
    assert "starte_scan" not in fabrik.messen_aufrufe()


# --- Wiederholungen: nur überspringbare Arten, höchstens 2 je Messung --------------------------


def test_wiederholung_geraetefehler_hoechstens_zweimal(tmp_path: Path) -> None:
    drehbuch = (StartFehler(vorgang=0), StartFehler(vorgang=1), StartFehler(vorgang=2))
    s, fabrik = _bereit(tmp_path, drehbuch=drehbuch)
    _starte_messen(s)
    for _ in range(MAX_WIEDERHOLUNGEN_SKRIPT):
        assert s.zustandsbild().durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
        s.entscheide(Fehlerentscheidung.WIEDERHOLEN)
        s.verarbeite()
    # Dritter Fehlschlag: die dritte Wiederholung wird nicht ausgeführt.
    assert s.zustandsbild().durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    s.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _scan_zaehler(fabrik) == 3  # erster Versuch plus 2 Wiederholungen
    assert "fehlerentscheidung_abgelehnt" in [a for a, _ in _ereignisse(s)]


def test_wiederholung_nach_keine_datei_ist_erlaubt(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path, drehbuch=(KeineDatei(vorgang=0),))
    _starte_messen(s)
    assert s.zustandsbild().eintraege[0].fehlerart == "keine_datei"
    s.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _scan_zaehler(fabrik) == 2


def test_ueberspringen_nach_verweigert_wird_zum_abbruch(tmp_path: Path) -> None:
    s, fabrik = _bereit(tmp_path, konfiguration=SimulatorKonfiguration(generator_aktiv=True))
    _starte_messen(s)
    s.entscheide(Fehlerentscheidung.UEBERSPRINGEN)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert _scan_zaehler(fabrik) == 0


def test_abbrechen_nach_fehler_bleibt_moeglich(tmp_path: Path) -> None:
    s, _ = _bereit(tmp_path, konfiguration=SimulatorKonfiguration(generator_aktiv=True))
    _starte_messen(s)
    s.entscheide(Fehlerentscheidung.ABBRECHEN)
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN


# --- Benachrichtigung blockiert nie ---------------------------------------------------------


def test_zustellfehler_der_benachrichtigung_blockiert_den_generatorpfad_nicht(
    tmp_path: Path,
) -> None:
    """Zustellfehler halten weder die Verweigerung noch den Abbruch noch das Gerät an."""
    uhr = Testuhr()
    buch = {
        "art": "ldv-benachrichtigung",
        "schema_version": 1,
        "adressbuch": {"Test": {"outlook": "test@example.invalid"}},
        "standard": ["Test"],
    }
    kanal = MailAttrappe("outlook", modus=AttrappenModus.FEHLER)
    benachrichtiger = Benachrichtiger(
        [kanal], pruefe_adressbuch(buch, "cd" * 32), frist_s=0.2, uhr=uhr
    )
    s, fabrik = _bereit(
        tmp_path,
        benachrichtiger=benachrichtiger,
        konfiguration=SimulatorKonfiguration(generator_aktiv=True),
    )
    _starte_messen(s)
    assert s.zustandsbild().durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    s.entscheide(Fehlerentscheidung.ABBRECHEN)
    s.verarbeite()
    assert benachrichtiger.warte_leer(10)
    bild = s.zustandsbild()
    assert bild.ergebnis is DurchgangErgebnis.ABGEBROCHEN and bild.interner_fehler is None
    assert _scan_zaehler(fabrik) == 0
    status = {z.status for z in benachrichtiger.zustellungen()}
    assert status and status <= {
        ZustellStatus.FEHLER,
        ZustellStatus.ZEITLIMIT,
        ZustellStatus.VERWORFEN,
    }
    kanal.gib_frei()


# --- Protokoll: optionales Feld, Schema 4 bleibt ---------------------------------------------


def test_protokollfeld_ist_optional_und_aeltere_protokolle_bleiben_lesbar(tmp_path: Path) -> None:
    from ldv_automation.protokoll.messprotokoll import (
        OPTIONALE_FELDER,
        SCHEMA_VERSION,
        lese_messprotokoll,
        schreibe_messprotokoll,
    )

    s, _ = _bereit(tmp_path)
    _starte_messen(s)
    ordner = Path(str(s.zustandsbild().durchgangsordner))
    datei = next(ordner.glob("*.protokoll.json"))
    gelesen = lese_messprotokoll(datei)
    assert "skript_freigabe" in gelesen and gelesen["schema_version"] == SCHEMA_VERSION == 4
    assert "skript_freigabe" in OPTIONALE_FELDER
    ohne = {k: v for k, v in gelesen.items() if k != "skript_freigabe"}
    alt = tmp_path / "alt.protokoll.json"
    schreibe_messprotokoll(alt, ohne)  # Feld darf fehlen
    assert "skript_freigabe" not in lese_messprotokoll(alt)
    # Das Ereignis durchgang_start nennt dieselbe Freigabe.
    zeilen = (ordner / "durchgang.ereignisse.jsonl").read_text(encoding="utf-8").splitlines()
    start = next(json.loads(z) for z in zeilen if json.loads(z).get("art") == "durchgang_start")
    assert "skript_freigabe" in json.dumps(start)
