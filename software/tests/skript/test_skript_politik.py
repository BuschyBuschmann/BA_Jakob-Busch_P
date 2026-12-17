"""Politik, Rückrufe, Pausenpunkte, Fehlerklassen und Live-Eingriffe der Skriptschnittstelle."""

from __future__ import annotations

from pathlib import Path

import pytest
from skript_hilfen import an_sync, oeffne_sync, set_datei

from ldv_automation.ablauf.steuerung import DurchgangErgebnis, DurchgangZustand
from ldv_automation.geraet.simulator import Haenger, StartFehler
from ldv_automation.sitzung import SitzungsEreignis
from ldv_automation.skript import (
    Anlass,
    Durchgang,
    DurchgangFehlgeschlagen,
    EntscheidungNoetig,
    FehlerPolitik,
    GeraetUnklar,
    PausenPolitik,
    Politik,
    SkriptFehler,
    SkriptTimeout,
)

# --- Politik ---------------------------------------------------------------------------------


def test_politik_standard_und_gueltige_werte() -> None:
    p = Politik()
    assert p.fehler is FehlerPolitik.ANHALTEN and p.max_wiederholungen == 0
    assert p.pausenpunkt is PausenPolitik.ANHALTEN
    w = Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2)
    assert w.max_wiederholungen == 2


@pytest.mark.parametrize("zahl", [3, 10, 1000])
def test_politik_lehnt_mehr_als_zwei_wiederholungen_beim_anlegen_ab(zahl: int) -> None:
    """N6, R-081: höchstens 2 Wiederholungen je Messung, schon beim Anlegen (A5-2)."""
    with pytest.raises(ValueError, match="höchstens 2"):
        Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=zahl)


@pytest.mark.parametrize(
    ("kwargs", "text"),
    [
        ({"fehler": FehlerPolitik.WIEDERHOLEN}, "Obergrenze"),
        ({"fehler": FehlerPolitik.WIEDERHOLEN, "max_wiederholungen": 0}, "Obergrenze"),
        ({"fehler": FehlerPolitik.ABBRECHEN, "max_wiederholungen": 2}, "nur bei"),
        ({"max_wiederholungen": -1}, "Ganzzahl"),
        ({"max_wiederholungen": True}, "Ganzzahl"),
        ({"max_wiederholungen": 1.5}, "Ganzzahl"),
        ({"fehler": "abbrechen"}, "Politik-Werte"),
        ({"pausenpunkt": "anhalten"}, "Politik-Werte"),
    ],
)
def test_politik_lehnt_ungueltiges_ab(kwargs: dict[str, object], text: str) -> None:
    with pytest.raises(ValueError, match=text):
        Politik(**kwargs)  # type: ignore[arg-type]


# --- Fehler --------------------------------------------------------------------------------


def _zwei_messungen(huelle: object, tmp_path: Path) -> None:
    huelle.messung("M1", set_datei(tmp_path))  # type: ignore[attr-defined]
    huelle.messung("M2", set_datei(tmp_path))  # type: ignore[attr-defined]


def test_fehler_anhalten_wirft_entscheidung_noetig_und_laesst_fortsetzen(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        d = s.starte_messung()
        with pytest.raises(EntscheidungNoetig) as fehler:
            d.warte()
        info = fehler.value.info
        assert info.art == "fehler" and info.name == "M1" and "ScanEx" in info.text
        assert fehler.value.durchgang is d
        assert d.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG  # der Durchgang bleibt stehen
        assert d.offener_fehler == info and d.offener_pausenpunkt is None
        d.wiederhole()  # Live-Eingriff nach der Ausnahme
        bericht = d.warte()
    assert bericht.vollstaendig and dict(bericht.zusammenfassung) == {"fertig": 2}
    protokolle = bericht.lese_messprotokolle()  # ein Protokoll je Versuch (auch bei Fehler)
    # in Messreihenfolge (Startzeit): M1 Versuch 1, M1 Versuch 2 (``…_v2``), M2
    assert [(p["name"], p["versuch"], p["status"]) for p in protokolle] == [
        ("M1", 1, "fehler"),
        ("M1", 2, "fertig"),
        ("M2", 1, "fertig"),
    ]


def test_fehler_abbrechen_ist_kein_stiller_erfolg(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        politik = Politik(fehler=FehlerPolitik.ABBRECHEN)
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.messen(politik=politik)
        assert not isinstance(fehler.value, GeraetUnklar)
        bericht = fehler.value.bericht
        assert bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN and not bericht.vollstaendig
        assert "abgebrochen" in str(fehler.value)
        # nicht streng: Bericht statt Ausnahme
        s.zuruecksetzen()
        nicht_streng = s.messen(politik=politik, streng=False)
        assert nicht_streng.ergebnis is DurchgangErgebnis.VOLLSTAENDIG  # Vorgang 1 gelingt


def test_fehler_ueberspringen_ist_vollstaendig_aber_nicht_fehlerfrei(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        bericht = s.messen(politik=Politik(fehler=FehlerPolitik.UEBERSPRINGEN))
    assert bericht.ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert not bericht.vollstaendig  # eine Messung ist übersprungen
    assert dict(bericht.zusammenfassung) == {"fertig": 1, "fehler": 1, "uebersprungen": 1}


def test_fehler_ueberspringen_setzt_den_haken_im_protokoll(tmp_path: Path) -> None:
    """R-019: ``UEBERSPRINGEN`` ist der Haken „bei Fehler überspringen“, sichtbar im Protokoll."""
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        bericht = s.messen(politik=Politik(fehler=FehlerPolitik.UEBERSPRINGEN))
    erstes = bericht.lese_messprotokolle()[0]
    assert "überspringen: an" in str(erstes["fehlerstrategie"])
    assert erstes["fehlerentscheidung"] == "ueberspringen"


def test_fehler_ueberspringen_laesst_geraet_unklar_stehen(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(Haenger(vorgang=0, stop_wirkt=False),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        with pytest.raises(GeraetUnklar):
            s.messen(politik=Politik(fehler=FehlerPolitik.UEBERSPRINGEN))


def test_fehler_wiederholen_mit_obergrenze(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0), StartFehler(vorgang=1)))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        bericht = s.messen(politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2))
    assert bericht.vollstaendig
    protokolle = bericht.lese_messprotokolle()
    assert [p["versuch"] for p in protokolle] == [1, 2, 3]  # zwei Fehlversuche, dritter gelingt
    assert protokolle[-1]["status"] == "fertig"


def test_wiederholen_bricht_an_der_obergrenze_ab(tmp_path: Path) -> None:
    huelle, _, fabrik = an_sync(
        tmp_path,
        drehbuch=(StartFehler(vorgang=0), StartFehler(vorgang=1), StartFehler(vorgang=2)),
    )
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.messen(politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2))
    assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    scans = [m for m in fabrik.erzeugt[0].aufgerufene_methoden() if m == "starte_scan"]
    assert len(scans) == 3  # erster Versuch + 2 Wiederholungen, nie mehr


def test_rueckruf_bei_fehler_hat_vorrang_vor_der_politik(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    gesehen: list[Anlass] = []
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        d = s.starte_messung()  # Politik ANHALTEN würde stoppen

        def rueckruf(anlass: Anlass) -> None:
            gesehen.append(anlass)
            d.ueberspringe()

        bericht = d.warte(bei_fehler=rueckruf)
    assert [a.name for a in gesehen] == ["M1"] and gesehen[0].art == "fehler"
    assert dict(bericht.zusammenfassung) == {"fertig": 1, "fehler": 1, "uebersprungen": 1}


def test_rueckruf_ohne_entscheidung_laesst_die_politik_gelten(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        aufrufe: list[Anlass] = []
        with pytest.raises(EntscheidungNoetig):
            s.messen(bei_fehler=aufrufe.append)  # tut nichts: ANHALTEN greift
        assert len(aufrufe) == 1


# --- Pausenpunkte ------------------------------------------------------------------------------


def _mit_pausenpunkt(s: object, tmp_path: Path) -> None:
    s.messung("M1", set_datei(tmp_path))  # type: ignore[attr-defined]
    s.pausenpunkt("Sensorkopf umsetzen")  # type: ignore[attr-defined]
    s.messung("M2", set_datei(tmp_path))  # type: ignore[attr-defined]


def test_pausenpunkt_anhalten_dann_bestaetigen_und_weiterwarten(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        _mit_pausenpunkt(s, tmp_path)
        d = s.starte_messung()
        with pytest.raises(EntscheidungNoetig) as fehler:
            d.warte()
        assert fehler.value.info.art == "pausenpunkt"
        assert fehler.value.info.text == "Sensorkopf umsetzen"
        assert d.zustand is DurchgangZustand.WARTET_AUF_BESTAETIGUNG
        assert d.offener_pausenpunkt == fehler.value.info and d.offener_fehler is None
        d.bestaetige()
        assert d.warte().vollstaendig


def test_pausenpunkt_bestaetigen_politik(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        _mit_pausenpunkt(s, tmp_path)
        bericht = s.messen(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
    assert dict(bericht.zusammenfassung) == {"fertig": 2}


def test_pausenpunkt_rueckruf_bestaetigt_oder_bricht_ab(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        _mit_pausenpunkt(s, tmp_path)
        d = s.starte_messung()
        texte: list[str] = []

        def bestaetigen(anlass: Anlass) -> None:
            texte.append(anlass.text)
            d.bestaetige()

        assert d.warte(bei_pausenpunkt=bestaetigen).vollstaendig
        assert texte == ["Sensorkopf umsetzen"]
        s.zuruecksetzen()
        d2 = s.starte_messung()
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            d2.warte(bei_pausenpunkt=lambda _a: d2.brich_ab())
        assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN


def test_pausenpunkt_rueckruf_bestaetigt_bei_politik_bestaetigen_nur_einmal(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        _mit_pausenpunkt(s, tmp_path)
        d = s.starte_messung(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
        aufrufe: list[str] = []

        def bestaetigen(anlass: Anlass) -> None:
            aufrufe.append(anlass.text)
            d.bestaetige()

        assert d.warte(bei_pausenpunkt=bestaetigen).vollstaendig
    assert aufrufe == ["Sensorkopf umsetzen"]


def test_fehler_rueckruf_beantwortet_selbst_ohne_entscheidung_noetig(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        d = s.starte_messung()  # Standardpolitik ANHALTEN
        bericht = d.warte(bei_fehler=lambda _a: d.wiederhole())
        assert bericht.vollstaendig and dict(bericht.zusammenfassung) == {"fertig": 2}
        s.zuruecksetzen()
        d2 = s.starte_messung()
        bericht2 = d2.warte(bei_fehler=lambda _a: d2.ueberspringe())
        assert bericht2.ergebnis is DurchgangErgebnis.VOLLSTAENDIG
        assert dict(bericht2.zusammenfassung) == {"fertig": 2}  # Vorgang 1 gelingt ohne Fehler


def test_fehler_rueckruf_bricht_selbst_ab(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        d = s.starte_messung()
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            d.warte(bei_fehler=lambda _a: d.brich_ab())
        assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN


def test_rueckruf_ohne_antwort_bei_fehler_laesst_die_politik_gelten(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        d = s.starte_messung()
        gesehen: list[Anlass] = []
        with pytest.raises(EntscheidungNoetig):
            d.warte(bei_fehler=gesehen.append)
        assert len(gesehen) == 1
        d.ueberspringe()
        assert d.warte().ergebnis is DurchgangErgebnis.VOLLSTAENDIG


def test_rueckruf_laeuft_je_wartezustand_hoechstens_einmal_auch_ueber_mehrere_warte(
    tmp_path: Path,
) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Erster")
        s.pausenpunkt("Zweiter")
        d = s.starte_messung()  # ANHALTEN
        gesehen: list[str] = []
        for _ in range(2):  # zweimal warten, ohne zu antworten: derselbe Wartezustand
            with pytest.raises(EntscheidungNoetig):
                d.warte(bei_pausenpunkt=lambda a: gesehen.append(a.text))
        assert gesehen == ["Erster"]  # Rückruf nicht erneut für denselben Wartezustand
        d.bestaetige()
        with pytest.raises(EntscheidungNoetig) as fehler:
            d.warte(bei_pausenpunkt=lambda a: gesehen.append(a.text))
        assert fehler.value.info.text == "Zweiter"
        assert gesehen == ["Erster", "Zweiter"]  # neuer Wartezustand: Rückruf läuft wieder
        d.bestaetige()
        assert d.warte().vollstaendig


def test_fehler_rueckruf_laeuft_je_wartezustand_hoechstens_einmal(tmp_path: Path) -> None:
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        _zwei_messungen(s, tmp_path)
        d = s.starte_messung()  # ANHALTEN
        gesehen: list[Anlass] = []
        for _ in range(2):
            with pytest.raises(EntscheidungNoetig):
                d.warte(bei_fehler=gesehen.append)
        assert len(gesehen) == 1
        d.ueberspringe()
        assert d.warte(bei_fehler=gesehen.append).ergebnis is DurchgangErgebnis.VOLLSTAENDIG
        assert len(gesehen) == 1  # kein weiterer Fehler, kein weiterer Rückruf


def test_bei_ereignis_bekommt_die_ereignisse(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        ereignisse: list[SitzungsEreignis] = []
        bericht = s.messen(bei_ereignis=ereignisse.append)
    arten = [e.art for e in ereignisse]
    assert "durchgang_start" in arten and "durchgang_beendet" in arten
    assert bericht.vollstaendig


# --- Gerät unklar ----------------------------------------------------------------------------


def test_geraet_unklar_wirft_geraet_unklar_und_haelt_die_sperre(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import os

    huelle, sitzung, _ = an_sync(tmp_path, drehbuch=(Haenger(vorgang=0, stop_wirkt=False),))
    with pytest.raises(GeraetUnklar) as fehler, huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=1.0)
        s.starte_messung().warte()
    bericht = fehler.value.bericht
    assert bericht.ergebnis is None and not bericht.vollstaendig  # noch nicht beendet
    assert isinstance(fehler.value, DurchgangFehlgeschlagen)
    # __exit__ hat getrennt, aber die Sperre bleibt (Gerätezustand unklar): Warnung auf stderr
    fehler_text = capsys.readouterr().err
    assert "Gerätezustand unklar" in fehler_text and "sperre --aufheben" in fehler_text
    bsperre = sitzung._bsperre
    assert bsperre is not None and bsperre.haelt
    assert sitzung.zustandsbild().ergebnis is DurchgangErgebnis.GERAET_UNKLAR
    assert bsperre._fd is not None
    os.close(bsperre._fd)  # Prozessende simuliert, damit der Test die Datei nicht festhält


# --- Zeit und Stillstand (synchroner Modus) -----------------------------------------------------


def test_timeout_und_stillstand_im_synchronen_modus(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        nie_gestartet = Durchgang(s, "x", Politik(), None)  # BEREIT, nichts ist unterwegs
        with pytest.raises(SkriptTimeout, match=r"nicht beendet nach 0\.01 s"):
            nie_gestartet.warte(timeout_s=0.01)
        with pytest.raises(SkriptTimeout, match="synchron nicht weiter"):
            nie_gestartet.warte()


def test_verworfener_start_wird_gemeldet(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        d = Durchgang(s, "x", Politik(), None)
        s._verwerfungen.append("Befehl 'start' verworfen: Zustand laeuft")
        with pytest.raises(SkriptFehler, match="Start verworfen: Befehl 'start' verworfen"):
            d.warte()


def test_live_eingriffe_im_falschen_zustand_nennen_den_grund(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        d = s.starte_messung()
        with pytest.raises(ValueError, match="nicht möglich"):
            d.pausiere()  # noch bereit: nichts läuft
        with pytest.raises(ValueError, match="nicht möglich"):
            d.setze_fort()
        with pytest.raises(ValueError, match="nicht möglich"):
            d.bestaetige()
        with pytest.raises(ValueError, match="nicht möglich"):
            d.wiederhole()
        with pytest.raises(ValueError, match="nicht möglich"):
            d.ueberspringe()
        with pytest.raises(ValueError, match="nicht möglich"):
            d.brich_ab()
        assert d.bild.durchgang is DurchgangZustand.BEREIT
        assert d.warte().vollstaendig


def test_pausenpunkt_rueckruf_ohne_entscheidung_laesst_die_politik_gelten(
    tmp_path: Path,
) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        s.pausenpunkt("Umsetzen")
        d = s.starte_messung()
        gesehen: list[Anlass] = []
        with pytest.raises(EntscheidungNoetig):
            d.warte(bei_pausenpunkt=gesehen.append)  # tut nichts: ANHALTEN greift
        assert [a.text for a in gesehen] == ["Umsetzen"]
        d.bestaetige()
        assert d.warte().vollstaendig


def test_nach_geraet_unklar_endet_der_durchgang_streng_mit_geraet_unklar(
    tmp_path: Path,
) -> None:
    import os

    huelle, sitzung, _ = an_sync(tmp_path, drehbuch=(Haenger(vorgang=0, stop_wirkt=False),))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=1.0)
        d = s.starte_messung()
        with pytest.raises(GeraetUnklar):
            d.warte()
        sitzung.trenne()  # Verbindung trennen, wie es die Oberfläche anbietet
        with pytest.raises(GeraetUnklar) as streng:
            d.warte()
        assert streng.value.bericht.ergebnis is DurchgangErgebnis.GERAET_UNKLAR
        locker = d.warte(streng=False)
        assert locker.ergebnis is DurchgangErgebnis.GERAET_UNKLAR and not locker.vollstaendig
    bsperre = sitzung._bsperre
    assert bsperre is not None and bsperre._fd is not None
    os.close(bsperre._fd)  # Prozessende simuliert


def test_betriebsart_wird_nach_getrennter_verbindung_neu_verbunden(tmp_path: Path) -> None:
    from ldv_automation.sitzung import Betriebsart

    with oeffne_sync(tmp_path, betriebsart=Betriebsart.TROCKENLAUF) as s:
        s.messung("M1", set_datei(tmp_path))
        s.sitzung.trenne()
        s.sitzung.verarbeite()
        assert not s.sitzung.zustandsbild().verbunden
        assert s.trockenlauf().vollstaendig  # verbindet selbst wieder, ohne Betriebsartwechsel
