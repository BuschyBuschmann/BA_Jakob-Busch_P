"""Inhalt der Abschnitte: Zahlen gleich dem Kern, R-055, Hinweise statt Lücken."""

from __future__ import annotations

import dataclasses
import math
from pathlib import Path

import ber_daten as bd
import pytest

from ldv_automation.auswertung import Annahmen, Auswertung, Messdaten, werte_aus
from ldv_automation.auswertung import laden as lademodul
from ldv_automation.auswertung.dateiangaben import (
    HINWEIS_FENSTER_ZETA,
    Dateiangaben,
    fenster_aus_code,
)
from ldv_automation.auswertung.export import METHODE_SPITZEN, sha256_datei
from ldv_automation.auswertung.laden import LadeFehler
from ldv_automation.auswertung.spitzen import Spitze
from ldv_automation.bericht import inhalt
from ldv_automation.bericht.anzeige import Bild, Text
from ldv_automation.darstellung import qualitaet
from ldv_automation.darstellung.auswahl import PaarCache
from ldv_automation.darstellung.formate import zahl_signifikant_text
from ldv_automation.gui import anzeige_aktionen, anzeige_auswerten

PAAR = ("Vib Z", "Ref1")


@pytest.fixture
def messdatei(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    return bd.lege_messdatei_an(tmp_path, monkeypatch)


def _aus(daten: Messdaten, annahmen: Annahmen | None = None) -> tuple[Auswertung, PaarCache]:
    aw = werte_aus(daten, annahmen=annahmen, baender=inhalt.gesamtband(daten.frequenz_hz))
    return aw, PaarCache(daten, annahmen=aw.annahmen)


@pytest.fixture(scope="module")
def platte() -> tuple[Auswertung, PaarCache]:
    return _aus(bd.messdaten())


@pytest.fixture(scope="module")
def ohne_referenz() -> tuple[Auswertung, PaarCache]:
    return _aus(bd.messdaten(referenz=False))


# --- Laden -----------------------------------------------------------------------------------


def test_lade_messung_nimmt_den_gespeicherten_pfad(messdatei: Path) -> None:
    g = inhalt.lade_messung(str(messdatei), sha256_datei(messdatei))
    assert g.messdaten.herkunft is not None
    assert g.messdaten.herkunft.pfad == str(messdatei)


@pytest.mark.parametrize("alt", ["D:\\Alte Daten\\{}", "/gibt/es/nicht/{}"])
def test_lade_messung_findet_die_datei_neben_dem_notebook(messdatei: Path, alt: str) -> None:
    g = inhalt.lade_messung(
        alt.format(messdatei.name), sha256_datei(messdatei), ordner=messdatei.parent
    )
    assert g.messdaten.herkunft is not None and Path(g.messdaten.herkunft.pfad) == messdatei


def test_lade_messung_weist_veraenderte_datei_ab(messdatei: Path) -> None:
    with pytest.raises(LadeFehler, match="verändert"):
        inhalt.lade_messung(str(messdatei), "ab" * 32)


def test_lade_messung_nimmt_bei_abweichung_die_passende_daneben(
    messdatei: Path, tmp_path: Path
) -> None:
    anders = tmp_path / messdatei.name
    anders.write_bytes(b"andere Messung gleichen Namens")
    g = inhalt.lade_messung(str(anders), sha256_datei(messdatei), ordner=messdatei.parent)
    assert g.messdaten.herkunft is not None and Path(g.messdaten.herkunft.pfad) == messdatei


def test_lade_messung_nennt_beide_orte_wenn_die_datei_fehlt(tmp_path: Path) -> None:
    with pytest.raises(LadeFehler, match="nicht gefunden") as info:
        inhalt.lade_messung("D:\\x\\neu.svd", "ab" * 32, ordner=tmp_path)
    assert "D:\\x\\neu.svd" in str(info.value) and str(tmp_path) in str(info.value)


# --- Auswahl ---------------------------------------------------------------------------------


def test_standard_paar_bevorzugt_vib_z() -> None:
    assert inhalt.standard_paar(bd.messdaten()) == PAAR
    assert inhalt.standard_paar(bd.messdaten(kanaele=("Vib X", "Vib Y"))) == ("Vib Y", "Ref1")
    assert inhalt.standard_paar(bd.messdaten(referenz=False)) is None


def test_antriebspunkt_wie_in_der_oberflaeche() -> None:
    for daten in (bd.messdaten(), bd.messdaten(ref2=False), bd.messdaten(referenz=False)):
        assert inhalt.antriebspunkt_aus(daten.cp) == anzeige_auswerten.waehle_antriebspunkt(
            daten.cp
        )


def test_spitzen_auswahl_hoechste_nach_frequenz(platte: tuple[Auswertung, PaarCache]) -> None:
    alle = platte[0].paare[PAAR].spitzen.spitzen
    assert len(alle) == len(bd.MODEN_HZ)
    zwei = inhalt.spitzen_auswahl(platte[0], PAAR, 2)
    assert sorted(zwei, key=lambda s: s.f_sp_hz) == list(zwei)
    assert {s.hoehe for s in zwei} == set(sorted((s.hoehe for s in alle), reverse=True)[:2])
    assert inhalt.spitzen_auswahl(platte[0], PAAR, 99) == alle
    assert inhalt.spitzen_auswahl(platte[0], PAAR, 0) == ()
    assert inhalt.spitzen_auswahl(platte[0], None, 5) == ()


# --- Texte -----------------------------------------------------------------------------------


def test_herkunft_nennt_datei_summe_zeit_version_und_einstellungen(messdatei: Path) -> None:
    g = lademodul.lade_svd(messdatei)
    text = inhalt.herkunft(g, "0.0.0 · Git-Hash alt").markdown
    assert sha256_datei(messdatei) in text
    assert "2026-10-12T14:03:00" in text and "0.0.0 · Git-Hash alt" in text
    assert "0,5 Hz" in text and "400 Hz" in text and "Ref1 [N]" in text.replace("\\", "")
    assert "andere Softwareversion" in text
    aktuell = inhalt.software_text()
    assert "andere Softwareversion" not in inhalt.herkunft(g, aktuell).markdown


def test_annahmen_mit_wert_und_status(platte: tuple[Auswertung, PaarCache]) -> None:
    aw = platte[0]
    text = inhalt.annahmen(aw).markdown
    zeilen = [z for z in text.split("\n") if z.startswith("| M")]
    assert len(zeilen) == len(aw.annahmen_liste)
    offen = sum(a.ist_annahme for a in aw.annahmen_liste)
    assert offen and sum("⚠" in z for z in zeilen) == offen
    assert f"{offen} von {len(zeilen)}" in text


def test_kennwerte_zeta_immer_mit_band_und_methode(platte: tuple[Auswertung, PaarCache]) -> None:
    aw = platte[0]
    text = inhalt.kennwerte(aw, PAAR).markdown
    for nr, s in enumerate(aw.paare[PAAR].spitzen.spitzen, start=1):
        zeile = next(z for z in text.split("\n") if z.startswith(f"| {nr} |"))
        assert zahl_signifikant_text(s.zeta, 2) in zeile
        assert METHODE_SPITZEN in zeile
        for grenze in (s.f_sp_hz, s.f_l_hz, s.f_r_hz):
            assert f"{grenze:.3f}".replace(".", ",") in zeile
    assert "Effektivwert" in text and "0,500" in text and "400,000" in text


def _spitze(**felder: float) -> Spitze:
    werte = {"f_l_hz": 99.0, "f_r_hz": 101.0, "zeta": 0.01, **felder}
    return Spitze(
        k=1, f_k_hz=100.0, f_sp_hz=100.0, hoehe=1.0, breite_3db_hz=2.0, q=50.0, delta=0.0,
        kennzeichen=("aufloesungsbegrenzt", "neu_unbekannt"), **werte,
    )  # fmt: skip


@pytest.mark.parametrize("felder", [{"f_l_hz": math.nan}, {"f_r_hz": math.nan}, {"zeta": math.nan}])
def test_kennwertzeile_ohne_vollstaendige_angabe_zeigt_kein_zeta(felder: dict[str, float]) -> None:
    zeile = inhalt.spitzen_zeile(1, _spitze(**felder))
    assert zeile[3:7] == ("–", "–", "–", "–")
    assert zeile[1] == "100,000"


def test_kennwertzeile_zeigt_kennzeichen() -> None:
    zeile = inhalt.spitzen_zeile(3, _spitze())
    assert zeile[0] == "3" and zeile[3:7] == ("0,010", "99,000", "101,000", METHODE_SPITZEN)
    assert zeile[7] == "⚠ auflösungsbegrenzt, neu_unbekannt"


def test_zeta_ohne_bandgrenzen_wird_gemeldet(platte: tuple[Auswertung, PaarCache]) -> None:
    aw = platte[0]
    erste, *rest = aw.paare[PAAR].spitzen.spitzen
    spitzen = dataclasses.replace(
        aw.paare[PAAR].spitzen, spitzen=(dataclasses.replace(erste, f_l_hz=math.nan), *rest)
    )
    paar = dataclasses.replace(aw.paare[PAAR], spitzen=spitzen)
    text = inhalt.kennwerte(dataclasses.replace(aw, paare={PAAR: paar}), PAAR).markdown
    assert "ζ ohne Bandgrenzen, nicht gezeigt: Nr. 1" in text


def test_grenzen_der_spitzensuche_stehen_bei_zeta(platte: tuple[Auswertung, PaarCache]) -> None:
    text = inhalt.kennwerte(platte[0], PAAR).markdown
    assert "Die Liste ist deshalb nicht vollständig." in text  # F3
    assert "erscheinen als eine Spitze" in text  # FG-02 3.9, F2
    leer, _cache = _aus(bd.messdaten(moden_hz=()))
    assert "Die Liste ist deshalb nicht vollständig." in inhalt.kennwerte(leer, PAAR).markdown


def test_fensterwarnung_steht_bei_zeta() -> None:
    """F1: Bei einem Fenster, das nicht Rechteck ist, ist ζ zu groß; der Hinweis muss dastehen."""
    fenster = fenster_aus_code(7, "aus Datei gelesen")
    datei = Dateiangaben(fenster={"Vib Z": fenster, "Ref1": fenster})
    aw, _cache = _aus(bd.messdaten(), Annahmen(datei=datei, w_rbw=1.5))
    assert f"⚠ {HINWEIS_FENSTER_ZETA}" in inhalt.kennwerte(aw, PAAR).markdown.replace("\\", "")
    aw, _cache = _aus(bd.messdaten())
    assert HINWEIS_FENSTER_ZETA not in inhalt.kennwerte(aw, PAAR).markdown


def test_schwingform_ohne_vibrometerkanal(platte: tuple[Auswertung, PaarCache]) -> None:
    aw, cache = platte
    paar = ("Ref2", "Ref1")
    formen = inhalt.spitzen_auswahl(aw, paar, 1)
    d = inhalt.schwingform(aw, cache, paar, formen, 1)
    assert "Kein Vibrometerkanal, keine Schwingform" in d.text.markdown


def test_pruefungen_auffaelliges_zuerst_und_worte_wie_im_pruefdialog(
    platte: tuple[Auswertung, PaarCache],
) -> None:
    worte = {k: w for k, (_symbol, w) in anzeige_aktionen._ERGEBNIS.items()}
    assert worte == inhalt.PRUEF_WORTE
    aw = platte[0]
    text = inhalt.pruefungen(aw).markdown
    zeilen = [z for z in text.split("\n") if z.startswith("| P-")]
    assert len(zeilen) == len(aw.pruefungen)
    rang = list(inhalt.PRUEF_RANG)
    folge = [
        next(r for r in rang if z.split(" | ")[1].endswith(inhalt.PRUEF_WORTE[r])) for z in zeilen
    ]
    assert folge == sorted(folge, key=rang.index)
    assert anzeige_auswerten.pruefung_text(aw.pruefungen) in text


def test_zahlen_in_pruefungen_und_annahmen_mit_dezimalkomma(
    platte: tuple[Auswertung, PaarCache],
) -> None:
    """FINAL-SW-2-REV N2: P-01 und M11 im Bericht mit Komma, die Auswertung bleibt unverändert."""
    aw = platte[0]
    p01 = next(p for p in aw.pruefungen if p.id == "P-01")
    m11 = next(a for a in aw.annahmen_liste if a.nr == "M11")
    p01 = dataclasses.replace(p01, grund="größtes Verhältnis 1.25 (Grenze 1 + 1e-05)")
    aw = dataclasses.replace(aw, pruefungen=(p01,))
    assert "größtes Verhältnis 1,25 (Grenze" in inhalt.pruefungen(aw).markdown
    zeile = next(z for z in inhalt.annahmen(aw).markdown.split("\n") if z.startswith("| M11"))
    assert "0.5" in m11.wert and "0,5" in zeile and "0.5" not in zeile


# --- Bilder ----------------------------------------------------------------------------------


def test_abschnitte_mit_referenz_liefern_bilder(platte: tuple[Auswertung, PaarCache]) -> None:
    aw, cache = platte
    formen = inhalt.spitzen_auswahl(aw, PAAR, 2)
    for d in (
        inhalt.spektrum(aw, cache),
        inhalt.frf(cache, PAAR),
        inhalt.spitzenkurve(cache, PAAR),
        inhalt.schwingform(aw, cache, PAAR, formen, 1),
    ):
        assert isinstance(d.bild, Bild)
        assert d.text.markdown
    assert "Betragsmittel" in inhalt.frf(cache, PAAR).text.markdown
    text = inhalt.schwingform(aw, cache, PAAR, formen, 2).text.markdown
    assert "Linie" in text and "relativ zum Bezugspunkt" in text and "M8" in text
    assert "2 von 4 Spitzen" in inhalt.formen_uebersicht(aw, PAAR, formen).markdown


def test_schwingform_ohne_eintrag_ist_ein_hinweis(platte: tuple[Auswertung, PaarCache]) -> None:
    aw, cache = platte
    d = inhalt.schwingform(aw, cache, PAAR, (), 1)
    assert isinstance(d.bild, Text) and "Keine Spitze Nr. 1" in d.text.markdown


def test_schwingform_bei_fehlender_komponente_ist_ein_hinweis() -> None:
    aw, cache = _aus(bd.messdaten(kanaele=("Vib Z",)))
    formen = inhalt.spitzen_auswahl(aw, PAAR, 1)
    d = inhalt.schwingform(aw, cache, PAAR, formen, 1)
    assert isinstance(d.bild, Text) and "Nicht verfügbar" in d.text.markdown


def test_schwingform_nur_betrag_wenn_kein_bezugspunkt() -> None:
    daten = bd.messdaten()
    for k in ("Vib X", "Vib Y", "Vib Z"):
        daten.ap[k][:] *= 10.0  # γ² = 0,1: kein Punkt mit γ² ≥ γ²_min
    aw, cache = _aus(daten)
    formen = inhalt.spitzen_auswahl(aw, PAAR, 1)
    assert formen
    d = inhalt.schwingform(aw, cache, PAAR, formen, 1)
    assert isinstance(d.bild, Bild)
    assert "nur der Betrag" in d.text.markdown and "Bezugspunkt" in d.text.markdown


def test_ohne_referenz_klare_hinweise(ohne_referenz: tuple[Auswertung, PaarCache]) -> None:
    aw, cache = ohne_referenz
    sp = inhalt.spektrum(aw, cache)
    assert isinstance(sp.bild, Bild) and "√AP" in sp.text.markdown
    assert inhalt.KEINE_REFERENZ in inhalt.frf(cache, None).text.markdown
    assert inhalt.KEINE_REFERENZ in inhalt.spitzenkurve(cache, None).text.markdown
    assert inhalt.KEINE_REFERENZ in inhalt.kennwerte(aw, None).markdown
    assert "Leistungsmittel Vib Z" in inhalt.kennwerte(aw, None).markdown
    assert inhalt.KEINE_REFERENZ in inhalt.formen_uebersicht(aw, None, ()).markdown


def test_ohne_spitzen_hinweis() -> None:
    aw, cache = _aus(bd.messdaten(moden_hz=()))
    assert aw.paare[PAAR].spitzen.spitzen == ()
    assert "Keine Spitze gefunden" in inhalt.kennwerte(aw, PAAR).markdown
    assert "Keine Spitze gefunden" in inhalt.formen_uebersicht(aw, PAAR, ()).markdown
    assert isinstance(inhalt.spitzenkurve(cache, PAAR).bild, Bild)


def test_ohne_mittelung_ist_die_kohaerenz_nicht_pruefbar() -> None:
    aw, cache = _aus(bd.messdaten(), Annahmen(n_d=1))
    formen = inhalt.spitzen_auswahl(aw, PAAR, 1)
    assert isinstance(inhalt.frf(cache, PAAR).bild, Bild)
    assert isinstance(inhalt.schwingform(aw, cache, PAAR, formen, 1).bild, Bild)


def test_ungueltige_punkte_werden_genannt() -> None:
    gueltig = (True, False, True, True, True, True)
    aw, cache = _aus(bd.messdaten(), Annahmen(gueltig=gueltig))
    assert "5" in inhalt.frf(cache, PAAR).text.markdown
    assert "1 von 6" in inhalt.annahmen(aw).markdown


def test_ohne_vib_kanal_kein_spektrum() -> None:
    aw, _cache = _aus(bd.messdaten())
    daten = dataclasses.replace(aw.daten, ap={"Ref1": aw.daten.ap["Ref1"]}, cp={})
    leer = PaarCache(daten, annahmen=Annahmen())
    d = inhalt.spektrum(dataclasses.replace(aw, daten=daten), leer)
    assert isinstance(d.bild, Text) and "Nicht verfügbar" in d.text.markdown


# --- Qualitätsmaße (R-079) -------------------------------------------------------------------


def test_qualitaetsmasse_fuer_die_gezeigten_formen(platte: tuple[Auswertung, PaarCache]) -> None:
    aw = platte[0]
    formen = inhalt.spitzen_auswahl(aw, PAAR, 2)
    masse = inhalt.qualitaetsmasse(aw, PAAR, formen)
    assert masse is not None and masse.auto_mac.spitzen == formen
    text = inhalt.antriebspunkt(masse).markdown
    assert "keine Bewertung" in text and "Ref2/Ref1" in text and "ganze Achse" in text
    karte = inhalt.kohaerenz(masse)
    assert isinstance(karte.bild, Bild) and "Leistungsanteil" in karte.text.markdown
    assert isinstance(inhalt.auto_mac(masse).bild, Bild)
    tabelle = inhalt.formentabelle(masse).markdown
    assert "2 von 4 Spitzen" in tabelle and qualitaet.FUSS_FORMEN.replace("<", "&lt;") in tabelle
    assert "2/(N+1) = 0,11 (N = 18)" in tabelle  # 2/19 = 0,105
    assert sum(z.startswith("| ") for z in tabelle.split("\n")) == 2 + 2


def test_qualitaetsmasse_ohne_referenz_und_ohne_spitze(
    ohne_referenz: tuple[Auswertung, PaarCache], platte: tuple[Auswertung, PaarCache]
) -> None:
    assert inhalt.qualitaetsmasse(ohne_referenz[0], None, ()) is None
    for f in (inhalt.antriebspunkt, inhalt.formentabelle):
        assert f(None).markdown == inhalt.KEINE_REFERENZ
    for g in (inhalt.kohaerenz, inhalt.auto_mac):
        assert g(None).text.markdown == inhalt.KEINE_REFERENZ
    leer = inhalt.qualitaetsmasse(platte[0], PAAR, ())
    assert "keine Spitze" in inhalt.kohaerenz(leer).text.markdown
    assert "Keine Spitze" in inhalt.auto_mac(leer).text.markdown
    assert "Keine Spitze" in inhalt.formentabelle(leer).markdown
