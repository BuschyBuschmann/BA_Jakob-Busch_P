"""R-090, ADR-053: ``SkriptSitzung.lade_set_datei`` (.set laden, Parameter anzeigen), Simulator.

Das Wechselverhalten (NUR_LESEN nach TROCKENLAUF) und die Betriebssperre werden mit dem Simulator
und der „psv“-Sperrregel geprüft; am echten Gerät ist nichts davon bestätigt.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest
from skript_hilfen import GIT, Fabrik, an_sync, messdaten, set_datei, sperrdatei

from ldv_automation.ablauf.einstellungen import EinstellungsLesung
from ldv_automation.ablauf.geraetestand import GeneratorStand, GeraeteStand
from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import GeraeteFehler
from ldv_automation.geraet.simulator import (
    DrehbuchEreignis,
    LadeFehler,
    SimulatorKonfiguration,
    TeilLaden,
)
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import (
    GeraetBelegt,
    SetLadeErgebnis,
    SetLadenFehlgeschlagen,
    SkriptFehler,
    SkriptSitzung,
    SkriptTimeout,
    an,
    baue_set_ladeergebnis,
)
from ldv_automation.sperre import ART_OBERFLAECHE, ART_SKRIPT, Betriebssperre

NUR_LESEN = Betriebsart.NUR_LESEN
TROCKENLAUF = Betriebsart.TROCKENLAUF


def _psv_sitzung(
    tmp_path: Path,
    *,
    betriebsart: Betriebsart = NUR_LESEN,
    fabrik: Fabrik | None = None,
    **sim: object,
) -> tuple[SkriptSitzung, Sitzung, Fabrik]:
    """Simulator, aber mit der Sperrregel der echten PSV (Sperre in jeder Betriebsart außer SIM)."""
    uhr = Testuhr()
    fabrik = fabrik or Fabrik(uhr, **sim)
    fabrik.uhr = uhr
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=betriebsart,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        betriebssperre=Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "x.py"),
        sperre_pflicht=lambda art: art is not Betriebsart.SIMULATOR,
        messen_start=betriebsart is Betriebsart.MESSEN,
    )
    return an(sitzung, synchron=True, simulator=True, uhr=uhr), sitzung, fabrik


def _aufrufe(fabrik: Fabrik) -> list[str]:
    return [n for g in fabrik.erzeugt for n, _ in g.aufrufe]


# --- 1: Laden im Simulator -------------------------------------------------------------------


def test_laden_im_simulator_liefert_parameter_mit_einheit(tmp_path: Path) -> None:
    datei = set_datei(tmp_path)
    huelle, _, _ = an_sync(tmp_path)
    with huelle as s:
        r = s.lade_set_datei(datei)
        assert isinstance(r, SetLadeErgebnis)
        assert r.ok and r.meldung is None
        assert r.pfad == str(datei.resolve())
        assert r.sha256 == hashlib.sha256(datei.read_bytes()).hexdigest()
        assert r.geraetezustand == "gestoppt"
        assert "fft.linien" in r.werte and "fft.bandbreite_hz" in r.werte
        assert r.messpunkte is not None and r.messpunkte > 0
        assert r.generator == "aus" and r.generator_amplitude_v == 0.0
        assert not r.gewechselt and r.betriebsart_vorher is r.betriebsart_nachher
        kurz = r.text()
        assert "basis.set" in kurz and "vom Gerät nach dem Laden gelesen" in kurz
        assert "fft.bandbreite_hz" in kurz and " Hz" in kurz
        assert f"Messpunkte: {r.messpunkte}" in kurz and "Generator: aus" in kurz
        assert "Kanal 1 (aktiv)" in kurz
        voll = r.text(voll=True)
        assert len(voll.splitlines()) > len(kurz.splitlines())
        assert " Frequenz:" in voll and " Kanäle:" in voll
        assert "Betriebsart gewechselt" not in kurz


def test_relativer_pfad_wird_absolut_aufgeloest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    datei = set_datei(tmp_path)
    monkeypatch.chdir(tmp_path)
    huelle, _, fabrik = an_sync(tmp_path)
    with huelle as s:
        r = s.lade_set_datei("basis.set")
        assert r.ok and r.pfad == str(datei.resolve())
    assert ("lade_einstellungen", (str(datei.resolve()),)) in fabrik.erzeugt[0].aufrufe


# --- 2: Wechsel NUR_LESEN nach TROCKENLAUF ---------------------------------------------------


def test_wechsel_nur_lesen_nach_trockenlauf_und_bleibt_so(tmp_path: Path) -> None:
    datei = set_datei(tmp_path)
    huelle, sitzung, fabrik = _psv_sitzung(tmp_path)
    fremd = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    with huelle as s:
        assert sitzung.betriebsart is NUR_LESEN
        r = s.lade_set_datei(datei)
        assert r.ok and r.gewechselt
        assert (r.betriebsart_vorher, r.betriebsart_nachher) == (NUR_LESEN, TROCKENLAUF)
        assert sitzung.betriebsart is TROCKENLAUF  # V1: bleibt
        assert "Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF (bleibt so)" in r.text()
        assert any("bleibt so" in h for h in r.hinweise)
        # Reihenfolge: Das Laden geschah am neuen (TROCKENLAUF-)Gerät, nicht am alten
        assert len(fabrik.erzeugt) == 2
        assert "lade_einstellungen" not in [n for n, _ in fabrik.erzeugt[0].aufrufe]
        assert "lade_einstellungen" in [n for n, _ in fabrik.erzeugt[1].aufrufe]
        # Betriebssperre blieb gehalten: ein fremdes Halten scheitert weiterhin
        assert sitzung.zustandsbild().sperre is not None
        stand = fremd.pruefe()
        assert stand.gesperrt
    fremd.gib_frei()


def test_betriebssperre_wird_ueber_den_wechsel_gehalten(tmp_path: Path) -> None:
    """Ein fremder Prozess kann zwischen Trennen und Neuverbinden nicht einsteigen."""
    fremd = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    gesehen: list[bool] = []
    uhr = Testuhr()

    class Beobachter(Fabrik):
        def __call__(self, art: Betriebsart):  # type: ignore[no-untyped-def]
            if art is TROCKENLAUF:  # mitten im Wechsel (altes Gerät getrennt, neues wird erzeugt)
                gesehen.append(fremd.pruefe().gesperrt)
            return super().__call__(art)

    huelle, _, _ = _psv_sitzung(tmp_path, fabrik=Beobachter(uhr))
    with huelle as s:
        assert s.lade_set_datei(set_datei(tmp_path)).ok
    assert gesehen == [True]


@pytest.mark.parametrize("art", [Betriebsart.SIMULATOR, TROCKENLAUF, Betriebsart.MESSEN])
def test_kein_wechsel_in_anderen_betriebsarten(tmp_path: Path, art: Betriebsart) -> None:
    # MESSEN braucht am Simulator Freigaben; die Hülle prüft hier nur, dass kein Wechsel erfolgt.
    huelle, sitzung, fabrik = _psv_sitzung(tmp_path, betriebsart=art)
    with huelle as s:
        if art is Betriebsart.MESSEN:
            assert sitzung.betriebsart is art
        r = s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert not r.gewechselt and r.betriebsart_vorher is art is r.betriebsart_nachher
        assert sitzung.betriebsart is art
        assert len(fabrik.erzeugt) == 1  # kein Gerätetausch


# --- 2b/2c: Vorprüfungen vor dem Wechsel -----------------------------------------------------


def test_durchgang_laeuft_wirft_und_laedt_nicht(tmp_path: Path) -> None:
    huelle, _, fabrik = _psv_sitzung(tmp_path, betriebsart=TROCKENLAUF)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.starte_trockenlauf()  # Durchgang läuft (Zustand der Steuerung)
        # Im synchronen Test kann das Zustandsbild dem Zustand der Steuerung hinterherhinken;
        # dann lehnt die Steuerung ab (Ergebnis statt ValueError). Beides lädt nichts.
        with pytest.raises((ValueError, SetLadenFehlgeschlagen), match=r"Durchgang|nicht möglich"):
            s.lade_set_datei(set_datei(tmp_path))
        assert len(fabrik.erzeugt) == 1  # kein Wechsel


@pytest.mark.parametrize("fall", ["unklar", "laeuft", "probe", "getrennt"])
def test_kein_wechsel_bei_unklar_probe_oder_ohne_verbindung(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fall: str
) -> None:
    import dataclasses

    huelle, sitzung, fabrik = _psv_sitzung(tmp_path)
    with huelle as s:
        echt = sitzung.zustandsbild
        aendern: dict[str, dict[str, object]] = {
            "unklar": {"durchgang": DurchgangZustand.GERAET_UNKLAR},
            "laeuft": {"durchgang": DurchgangZustand.LAEUFT},
            "probe": {"probe_aktiv": True},
            "getrennt": {"verbindung": None},  # ``verbunden`` hängt an ``verbindung``
        }
        aenderung = aendern[fall]
        monkeypatch.setattr(
            sitzung,
            "zustandsbild",
            lambda: dataclasses.replace(echt(), **aenderung),  # type: ignore[arg-type]
        )
        with pytest.raises(ValueError, match=r"unklar|nicht möglich|Probe|verbunden"):
            s.lade_set_datei(set_datei(tmp_path))
        monkeypatch.undo()
        assert sitzung.betriebsart is NUR_LESEN and len(fabrik.erzeugt) == 1
        assert "lade_einstellungen" not in _aufrufe(fabrik)


def test_nicht_gestoppt_kein_wechsel_nichts_geladen(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _psv_sitzung(
        tmp_path, konfiguration=SimulatorKonfiguration(fremde_messung=True)
    )
    with huelle as s:
        with pytest.raises(SetLadenFehlgeschlagen) as info:
            s.lade_set_datei(set_datei(tmp_path))
        e = info.value.ergebnis
        assert not e.ok and not e.gewechselt and e.betriebsart_nachher is NUR_LESEN
        assert "nicht gestoppt" in str(info.value) and "nichts geladen" in str(info.value)
        assert sitzung.betriebsart is NUR_LESEN and len(fabrik.erzeugt) == 1
        e2 = s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert not e2.ok and e2.messpunkte is None and e2.generator == "unbekannt"


def test_nicht_gestoppt_im_geraetethread_nichts_geladen(tmp_path: Path) -> None:
    """In TROCKENLAUF entscheidet die fail-closed-Prüfung im Geräte-Thread (kein Wechsel)."""
    huelle, _, fabrik = _psv_sitzung(
        tmp_path,
        betriebsart=TROCKENLAUF,
        konfiguration=SimulatorKonfiguration(fremde_messung=True),
    )
    with huelle as s:
        r = s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert not r.ok and "nichts geladen" in (r.meldung or "")
        assert r.messpunkte is None and r.generator == "unbekannt"
        assert not any("Generator in der .set AKTIV" in h for h in r.hinweise)
    assert "lade_einstellungen" not in _aufrufe(fabrik)


# --- 2d: Rückfall bei Fehler des Wechsels ----------------------------------------------------


class _KaputtFuerTrockenlauf(Fabrik):
    """Erzeugt für TROCKENLAUF kein Gerät (``GeraeteFehler``), solange ``kaputt`` gilt."""

    kaputt = True

    def __call__(self, art: Betriebsart):  # type: ignore[no-untyped-def]
        if art is TROCKENLAUF and self.kaputt:
            raise GeraeteFehler("Testfehler: kein Gerät", methode="fabrik")
        return super().__call__(art)


def test_rueckfall_wenn_trockenlauf_geraet_nicht_erzeugt_wird(tmp_path: Path) -> None:
    fabrik = _KaputtFuerTrockenlauf()
    huelle, sitzung, _ = _psv_sitzung(tmp_path, fabrik=fabrik)
    with huelle as s:
        with pytest.raises(SetLadenFehlgeschlagen) as info:
            s.lade_set_datei(set_datei(tmp_path))
        e = info.value.ergebnis
        assert not e.ok and not e.gewechselt
        assert "fehlgeschlagen" in str(info.value) and "wiederhergestellt" in str(info.value)
        assert sitzung.betriebsart is NUR_LESEN
        assert sitzung.zustandsbild().verbunden  # nie ohne Gerät stehen lassen
        assert "lade_einstellungen" not in _aufrufe(fabrik)
        # die Sitzung ist weiter benutzbar
        fabrik.kaputt = False
        assert s.lade_set_datei(set_datei(tmp_path)).gewechselt


def test_rueckfall_scheitert_ebenfalls_meldet_tatsaechlichen_zustand(tmp_path: Path) -> None:
    class AllesKaputt(_KaputtFuerTrockenlauf):
        gestartet = False

        def __call__(self, art: Betriebsart):  # type: ignore[no-untyped-def]
            if self.gestartet:  # nur der erste Aufruf (Öffnen) gelingt
                raise GeraeteFehler("Testfehler: kein Gerät", methode="fabrik")
            self.gestartet = True
            return Fabrik.__call__(self, art)

    huelle, sitzung, _ = _psv_sitzung(tmp_path, fabrik=AllesKaputt())
    with huelle as s:
        r = s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert not r.ok and "Wiederherstellung fehlgeschlagen" in (r.meldung or "")
        assert "nicht verbunden" in (r.meldung or "") and "nichts geladen" in (r.meldung or "")
        assert r.betriebsart_nachher is sitzung.betriebsart is NUR_LESEN
        assert not sitzung.zustandsbild().verbunden


def test_wechsel_und_rueckfall_scheitern_sitzung_steht_ohne_geraet_in_trockenlauf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Wechsel gelingt halb (Betriebsart gesetzt, Verbinden scheitert), Rückfall scheitert auch."""

    class NurTrockenlauf(Fabrik):
        geoeffnet = False

        def __call__(self, art: Betriebsart):  # type: ignore[no-untyped-def]
            if self.geoeffnet and art is not TROCKENLAUF:
                raise GeraeteFehler("Testfehler: kein Gerät", methode="fabrik")
            self.geoeffnet = True
            return super().__call__(art)

    huelle, sitzung, fabrik = _psv_sitzung(tmp_path, fabrik=NurTrockenlauf())
    with huelle as s:

        def verbinden_scheitert() -> None:
            raise SkriptFehler("Verbinden gescheitert (Test)")

        monkeypatch.setattr(s, "_verbinde", verbinden_scheitert)
        r = s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert sitzung.betriebsart is TROCKENLAUF and not sitzung.zustandsbild().verbunden
        assert not r.ok and "nichts geladen" in (r.meldung or "")
        assert "Wiederherstellung fehlgeschlagen" in (r.meldung or "")
        # Der Wechsel ist geschehen, ein Gerät fehlt: das Ergebnis darf kein „bleibt so“ als Erfolg
        # darstellen.
        assert r.gewechselt and r.betriebsart_nachher is TROCKENLAUF
        text = r.text()
        assert "bleibt so" not in text and "nichts geladen" in text
        assert not any("Schreibzugriffe" in h for h in r.hinweise)
        assert "lade_einstellungen" not in _aufrufe(fabrik)


def test_skriptfehler_beim_warten_bleibt_ausnahme_sitzung_bleibt_in_trockenlauf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dokumentiertes Ist-Verhalten: ein ``SkriptFehler`` beim Warten wird auch bei
    ``streng=False`` nicht zum Ergebnis; die Sitzung bleibt nach dem Wechsel in TROCKENLAUF."""
    huelle, sitzung, _ = _psv_sitzung(tmp_path)
    with huelle as s:
        echt = s._warte_bis

        def warte(bedingung, **kw):  # type: ignore[no-untyped-def]
            if kw.get("was") == ".set laden":
                raise SkriptFehler(".set laden fehlgeschlagen: Testfehler im Geräte-Thread")
            return echt(bedingung, **kw)

        monkeypatch.setattr(s, "_warte_bis", warte)
        with pytest.raises(SkriptFehler, match="Testfehler im Geräte-Thread"):
            s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert sitzung.betriebsart is TROCKENLAUF  # Wechsel war erfolgt und bleibt


def test_geraetbelegt_beim_wechsel_wird_ergebnis_statt_ausnahme(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung, _ = _psv_sitzung(tmp_path)
    with huelle as s:

        def bricht(_ziel: Betriebsart) -> None:
            raise SkriptFehler("Wechsel gescheitert (Test)")

        monkeypatch.setattr(s, "_stelle_betriebsart", bricht)
        r = s.lade_set_datei(set_datei(tmp_path), streng=False)
        assert not r.ok and "Wechsel gescheitert (Test)" in (r.meldung or "")
        assert sitzung.betriebsart is NUR_LESEN and sitzung.zustandsbild().verbunden


# --- 2e/2f: Freigabe, Nachweis, Merker -------------------------------------------------------


def test_freigabe_und_trockenlauf_nachweis_bleiben_unberuehrt(tmp_path: Path) -> None:
    from ldv_automation.skript import SkriptFreigabe

    huelle, sitzung, _ = _psv_sitzung(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=60)
        sitzung.erteile_skript_freigabe(SkriptFreigabe(aufbau_geprueft=True))
        freigabe_vorher = sitzung._gueltige_freigabe()
        assert freigabe_vorher is not None
        assert s.lade_set_datei(set_datei(tmp_path)).gewechselt
        assert sitzung._gueltige_freigabe() == freigabe_vorher  # nicht verbraucht
    # Trockenlauf-Nachweis: ein .set-Laden erzeugt keinen
    huelle2, sitzung2, _ = _psv_sitzung(tmp_path / "b")
    with huelle2 as s2:
        s2.lade_set_datei(set_datei(tmp_path / "b"))
        assert sitzung2.steuerung.momentaufnahme().trockenlauf_ok is False


def test_geladene_set_wird_gemerkt_und_geht_bei_naechstem_wechsel_verloren(
    tmp_path: Path,
) -> None:
    """Charakterisierung (Ist-Verhalten, ADR-036): Der Merker überlebt nur Wechsel-freie Wege."""
    datei = set_datei(tmp_path)
    huelle, sitzung, _ = _psv_sitzung(tmp_path)
    with huelle as s:
        r = s.lade_set_datei(datei)
        merker = sitzung.steuerung._geladene_set
        assert merker is not None and merker.pfad == r.pfad and merker.sha256 == r.sha256
        s.lade_set_datei(datei)  # kein weiterer Wechsel: bleibt
        assert sitzung.steuerung._geladene_set is not None
        s._stelle_betriebsart(Betriebsart.SIMULATOR)  # irgendein späterer Wechsel
        assert sitzung.steuerung._geladene_set is None


# --- 3 bis 9: Fehlerfälle ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "inhalt", "text"),
    [("fehlt.set", None, "existiert nicht"), ("daten.txt", b"x", "Endung .set")],
)
def test_datei_fehler_vor_jedem_geraetezugriff_und_ohne_wechsel(
    tmp_path: Path, name: str, inhalt: bytes | None, text: str
) -> None:
    pfad = tmp_path / name
    if inhalt is not None:
        pfad.write_bytes(inhalt)
    huelle, sitzung, fabrik = _psv_sitzung(tmp_path)
    with huelle as s:
        for ungueltig in (pfad, "", "."):
            with pytest.raises(ValueError, match=text if ungueltig == pfad else "kein Pfad"):
                s.lade_set_datei(ungueltig)
        assert sitzung.betriebsart is NUR_LESEN and len(fabrik.erzeugt) == 1
        assert "lade_einstellungen" not in _aufrufe(fabrik)


def test_ladefehler_streng_wirft_nicht_streng_liefert_teilzustand(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(
        tmp_path, drehbuch=(LadeFehler(vorgang=0, text="Testfehler beim Laden"),)
    )
    with huelle as s, pytest.raises(SetLadenFehlgeschlagen, match="Teilzustand"):
        s.lade_set_datei(set_datei(tmp_path))
    huelle2, _, _ = an_sync(
        tmp_path / "b", drehbuch=(LadeFehler(vorgang=0, text="Testfehler beim Laden"),)
    )
    with huelle2 as s2:
        r = s2.lade_set_datei(set_datei(tmp_path / "b"), streng=False)
        assert not r.ok and "Testfehler beim Laden" in (r.meldung or "")
        assert "Teilzustand" in (r.meldung or "") and r.werte  # Stand nach dem Fehlschlag gelesen
        assert "FEHLER" in r.text()


def test_modus_ungleich_fft_gibt_hinweis(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(TeilLaden(vorgang=0, modus="Time"),))
    with huelle as s:
        r = s.lade_set_datei(set_datei(tmp_path))
        assert r.ok and any("Modus nach dem Laden 'Time'" in h for h in r.hinweise)
        assert "Modus nach dem Laden" in r.text()


def test_generator_aktiv_nach_dem_laden_warnt_bleibt_aber_ok(tmp_path: Path) -> None:
    huelle, _, fabrik = an_sync(
        tmp_path, konfiguration=SimulatorKonfiguration(generator_aktiv=True)
    )
    with huelle as s:
        r = s.lade_set_datei(set_datei(tmp_path))
        assert r.ok and r.generator == "aktiv"
        assert any("Generator in der .set AKTIV" in h for h in r.hinweise)
        assert "Generator: aktiv" in r.text() and "AKTIV" in r.text()
    gerufen = [n for n, _ in fabrik.erzeugt[0].aufrufe]
    assert not any(
        n.startswith(("starte_anregung", "setze_generator", "setze_laser")) for n in gerufen
    )


def test_generator_unbekannt_wird_nie_als_aus_angezeigt(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, konfiguration=SimulatorKonfiguration(generator_aktiv=None))
    with huelle as s:
        r = s.lade_set_datei(set_datei(tmp_path))
        assert r.generator == "unbekannt"
        assert "Generator: unbekannt" in r.text() and "Generator: aus" not in r.text()
        assert any("unbekannt" in h and "nicht als aus" in h for h in r.hinweise)


def test_zeitueberschreitung_nennt_nicht_blind_wiederholen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, _, _ = an_sync(tmp_path)
    with huelle as s:

        def zu_langsam(*_a: object, **_k: object) -> None:
            raise SkriptTimeout(".set laden: nach 300 s nicht erreicht")

        monkeypatch.setattr(s, "_warte_bis", zu_langsam)
        with pytest.raises(SkriptTimeout, match="nicht blind wiederholen"):
            s.lade_set_datei(set_datei(tmp_path))


def test_messung_laedt_danach_unveraendert_ihre_set(tmp_path: Path) -> None:
    datei = set_datei(tmp_path)
    huelle, _, fabrik = an_sync(tmp_path)
    with huelle as s:
        assert s.lade_set_datei(datei).ok
        s.messung("M1", datei)
        assert s.starte_messung().warte().vollstaendig
    assert [n for n, _ in fabrik.erzeugt[0].aufrufe].count("lade_einstellungen") == 2


# --- E2: Formatierung als reine Funktion -------------------------------------------------------


def _lesung(**kw: object) -> EinstellungsLesung:
    args: dict[str, object] = {
        "anfrage": 1,
        "ok": True,
        "meldung": None,
        "zeit": datetime(2026, 12, 21, tzinfo=UTC),
        "werte": {
            "allgemein.modus": "Fft",
            "fft.bandbreite_hz": 5000.0,
            "fft.linien": 400,
            "kanal.1.aktiv": True,
            "kanal.1.name": "Ref",
            "kanal.2.aktiv": False,
            "kanal.2.name": "Aus",
        },
        "nicht_lesbar": {
            "kanal.1.eingangsbereich_v": "Der Kanal unterstützt keinen Eingangsbereich."
        },
        "geraetezustand": "gestoppt",
    }
    args.update(kw)
    return EinstellungsLesung(**args)  # type: ignore[arg-type]


def _stand(pfad: str, aktiv: bool | None = False) -> GeraeteStand:
    return GeraeteStand(
        messpunkte=153,
        generator=GeneratorStand(generatoren_an=False, aktiv=aktiv, amplitude_v=0.0, anzahl=1),
        quelle=f"nach Laden von {pfad}",
        zeit=datetime(2026, 12, 21, tzinfo=UTC),
    )


def test_formatierung_kurz_voll_nicht_lesbar_und_einheiten() -> None:
    e = baue_set_ladeergebnis(
        pfad="/x/platte.set",
        sha256="ab" * 32,
        lesung=_lesung(),
        stand=_stand("/x/platte.set"),
        vorher=NUR_LESEN,
        nachher=TROCKENLAUF,
    )
    kurz = e.text()
    assert "platte.set (SHA-256 abababababab...)" in kurz
    assert "fft.bandbreite_hz: 5000 Hz" in kurz and "fft.linien: 400" in kurz
    assert (
        "kanal.1.eingangsbereich_v: \N{EN DASH} (Der Kanal unterstützt keinen Eingangsbereich.)"
        in kurz
    )
    assert "Kanal 1 (aktiv)" in kurz and "Kanal 2" not in kurz  # nur aktive Kanäle
    assert "Messpunkte: 153" in kurz and "Generator: aus (Amplitude 0 V)" in kurz
    assert "Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF (bleibt so)" in kurz
    voll = e.text(voll=True)
    assert "kanal.2.name: Aus" in voll and "kanal.2.name" not in kurz
    assert voll.index(" Allgemein:") < voll.index(" Kanäle:") < voll.index(" Frequenz:")


def test_stand_eines_frueheren_laden_zaehlt_nicht(tmp_path: Path) -> None:
    pfad = "/x/a.set"
    alt = baue_set_ladeergebnis(
        pfad=pfad,
        sha256=None,
        lesung=_lesung(ok=False, meldung="Gerät nicht gestoppt, nichts geladen"),
        stand=_stand(pfad),
        vorher=TROCKENLAUF,
        nachher=TROCKENLAUF,
    )
    assert not alt.ok and alt.messpunkte is None and alt.generator == "unbekannt"
    anderer = baue_set_ladeergebnis(
        pfad=pfad,
        sha256=None,
        lesung=_lesung(),
        stand=_stand("/x/b.set"),
        vorher=TROCKENLAUF,
        nachher=TROCKENLAUF,
    )
    assert anderer.messpunkte is None and anderer.generator == "unbekannt"
    fehler = GeraeteStand(
        messpunkte=None,
        generator=GeneratorStand(generatoren_an=None, aktiv=None, amplitude_v=None, anzahl=None),
        quelle=f"nach Laden von {pfad}",
        zeit=datetime(2026, 12, 21, tzinfo=UTC),
        fehler="Stand nicht lesbar: x",
    )
    nl = baue_set_ladeergebnis(
        pfad=pfad,
        sha256=None,
        lesung=_lesung(ok=False, meldung="geladen, nicht lesbar"),
        stand=fehler,
        vorher=TROCKENLAUF,
        nachher=TROCKENLAUF,
    )
    assert nl.generator == "unbekannt" and not nl.ok
    assert "SHA-256 nicht lesbar" in nl.text()


def test_zwei_generatoren_oder_generatoren_an_sind_nie_aus() -> None:
    pfad = "/x/a.set"
    mehr = GeraeteStand(
        messpunkte=1,
        generator=GeneratorStand(generatoren_an=False, aktiv=False, amplitude_v=0.0, anzahl=2),
        quelle=f"nach Laden von {pfad}",
        zeit=datetime(2026, 12, 21, tzinfo=UTC),
    )
    e = baue_set_ladeergebnis(
        pfad=pfad,
        sha256=None,
        lesung=_lesung(),
        stand=mehr,
        vorher=TROCKENLAUF,
        nachher=TROCKENLAUF,
    )
    assert e.generator == "unbekannt"
    an_ = GeraeteStand(
        messpunkte=1,
        generator=GeneratorStand(generatoren_an=True, aktiv=False, amplitude_v=1.0, anzahl=1),
        quelle=f"nach Laden von {pfad}",
        zeit=datetime(2026, 12, 21, tzinfo=UTC),
    )
    assert (
        baue_set_ladeergebnis(
            pfad=pfad,
            sha256=None,
            lesung=_lesung(),
            stand=an_,
            vorher=TROCKENLAUF,
            nachher=TROCKENLAUF,
        ).generator
        == "aktiv"
    )


def test_ergebnisklassen_sind_importierbar_und_stabil() -> None:
    assert issubclass(SetLadenFehlgeschlagen, SkriptFehler)
    assert GeraetBelegt is not None and DrehbuchEreignis is not None
