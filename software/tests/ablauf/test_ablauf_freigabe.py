"""A5-1 (R-081, ADR-042): reine Prüffunktion der Skript-Freigabe (Tabellentests, ohne Gerät)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from ldv_automation.ablauf.fehlerstrategie import IMMER_ANHALTEN, FehlerArt
from ldv_automation.ablauf.freigabe import (
    BEMERKUNG_MAX_ZEICHEN,
    MAX_WIEDERHOLUNGEN_SKRIPT,
    WIEDERHOLBAR_SKRIPT,
    FreigabeAbgelehnt,
    FreigabeLage,
    FreigabeNachweis,
    SkriptFreigabe,
    fehlende_bedingungen,
    messung_definition,
    protokollfeld,
    pruefe_freigabe,
    wiederholung_erlaubt,
)
from ldv_automation.domaene.eintraege import Messung

GUT = FreigabeLage(
    freigabe_vorhanden=True,
    erste_messung_unveraendert=True,
    verbunden=True,
    gestoppt=True,
    meldungen_unterdrueckt=True,
    git_hash="a" * 40,
    git_dirty=False,
    git_grund=None,
    wurzel_ok=True,
    wurzel_text="Messdaten-Wurzel beschreibbar: D:/Messdaten",
    sperre_gehalten=True,
    probe_aktiv=False,
    ruhe=True,
    trockenlauf_ok=True,
)

NAMEN = [
    "freigabe",
    "erste_messung",
    "verbindung",
    "geraet_gestoppt",
    "meldungen_unterdrueckt",
    "git_hash",
    "git_sauber",
    "messdaten_wurzel",
    "betriebssperre",
    "keine_probe",
    "kein_durchgang",
    "trockenlauf",
]


def _erfuellt(lage: FreigabeLage) -> dict[str, bool]:
    return {b.name: b.erfuellt for b in pruefe_freigabe(lage)}


def test_alles_erfuellt_meldet_keine_luecke() -> None:
    bedingungen = pruefe_freigabe(GUT)
    assert [b.name for b in bedingungen] == NAMEN
    assert fehlende_bedingungen(bedingungen) == ()
    assert all(b.text for b in bedingungen)  # jede Bedingung hat einen Text


@pytest.mark.parametrize(
    ("aenderung", "erwartet_offen"),
    [
        ({"freigabe_vorhanden": False}, {"freigabe", "erste_messung"}),
        ({"erste_messung_unveraendert": False}, {"erste_messung"}),
        ({"verbunden": False}, {"verbindung", "geraet_gestoppt", "meldungen_unterdrueckt"}),
        ({"gestoppt": False}, {"geraet_gestoppt"}),
        ({"meldungen_unterdrueckt": False}, {"meldungen_unterdrueckt"}),
        ({"git_hash": None, "git_grund": "git fehlt"}, {"git_hash"}),
        ({"git_dirty": True}, {"git_sauber"}),
        ({"git_dirty": None}, {"git_sauber"}),
        ({"wurzel_ok": False, "wurzel_text": "Messdaten-Wurzel fehlt"}, {"messdaten_wurzel"}),
        ({"sperre_gehalten": False}, {"betriebssperre"}),
        ({"probe_aktiv": True}, {"keine_probe"}),
        ({"ruhe": False}, {"kein_durchgang"}),
        ({"trockenlauf_ok": False}, {"trockenlauf"}),
    ],
)
def test_jede_bedingung_einzeln_gemeldet(
    aenderung: dict[str, object], erwartet_offen: set[str]
) -> None:
    lage = replace(GUT, **aenderung)  # type: ignore[arg-type]
    offen = {name for name, ok in _erfuellt(lage).items() if not ok}
    assert offen == erwartet_offen
    assert len(fehlende_bedingungen(pruefe_freigabe(lage))) == len(erwartet_offen)


@pytest.mark.parametrize(("dirty", "erfuellt"), [(False, True), (True, False), (None, False)])
def test_git_dirty_nur_false_gibt_frei(dirty: bool | None, erfuellt: bool) -> None:
    """N6: ``git_dirty`` ``True`` und ``None`` (unbekannt) sperren (fail-closed)."""
    ergebnis = {b.name: b for b in pruefe_freigabe(replace(GUT, git_dirty=dirty))}
    assert ergebnis["git_sauber"].erfuellt is erfuellt
    if not erfuellt:
        assert "git_dirty" in ergebnis["git_sauber"].text or "lokale" in ergebnis["git_sauber"].text


def test_mehrere_luecken_werden_alle_genannt() -> None:
    lage = replace(GUT, git_dirty=True, sperre_gehalten=False, trockenlauf_ok=False)
    assert len(fehlende_bedingungen(pruefe_freigabe(lage))) == 3
    fehler = FreigabeAbgelehnt(fehlende_bedingungen(pruefe_freigabe(lage)))
    assert len(fehler.fehlend) == 3 and "nicht freigegeben" in str(fehler)


def test_freigabe_abgelehnt_ohne_texte_hat_trotzdem_meldung() -> None:
    assert "nicht freigegeben" in str(FreigabeAbgelehnt(()))


# --- SkriptFreigabe -------------------------------------------------------------------------


def test_freigabe_braucht_ausdrueckliche_erklaerung() -> None:
    f = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau am 16.12. geprüft")
    assert f.aufbau_geprueft is True and f.bemerkung is not None
    with pytest.raises(TypeError):  # kein Standardwert
        SkriptFreigabe()  # type: ignore[call-arg]
    with pytest.raises(TypeError):  # keyword-only
        SkriptFreigabe(True)  # type: ignore[call-arg]


@pytest.mark.parametrize("wert", [False, 1, "ja", None])
def test_freigabe_lehnt_alles_ausser_true_ab(wert: object) -> None:
    with pytest.raises(ValueError, match="aufbau_geprueft"):
        SkriptFreigabe(aufbau_geprueft=wert)  # type: ignore[arg-type]


@pytest.mark.parametrize("bemerkung", [5, "x" * (BEMERKUNG_MAX_ZEICHEN + 1)])
def test_freigabe_bemerkung_wird_geprueft(bemerkung: object) -> None:
    with pytest.raises(ValueError, match="bemerkung"):
        SkriptFreigabe(aufbau_geprueft=True, bemerkung=bemerkung)  # type: ignore[arg-type]


def test_freigabe_bemerkung_an_der_grenze_ist_gueltig() -> None:
    f = SkriptFreigabe(aufbau_geprueft=True, bemerkung="x" * BEMERKUNG_MAX_ZEICHEN)
    assert f.bemerkung is not None and len(f.bemerkung) == BEMERKUNG_MAX_ZEICHEN


def test_protokollfeld_enthaelt_nachweis_und_zusatz() -> None:
    m = Messung(name="M1", einstellungsdatei="a.set")
    nachweis = FreigabeNachweis(
        freigabe=SkriptFreigabe(aufbau_geprueft=True, bemerkung="b"),
        erste_messung=messung_definition(m),
        erste_messung_id=str(m.id),
        messreihe_sha256="0" * 64,
        erteilt="2026-12-16T10:00:00+01:00",
    )
    feld = protokollfeld(nachweis, {"git_hash": "h", "wiederholungen_max_je_messung": 2})
    assert feld["aufbau_geprueft"] is True and feld["bemerkung"] == "b"
    assert feld["erste_messung_id"] == str(m.id) and feld["git_hash"] == "h"
    assert feld["messreihe_sha256"] == "0" * 64 and feld["erteilt"].startswith("2026-12-16")  # type: ignore[attr-defined]


def test_messungsdefinition_ignoriert_laufdaten_nicht_aber_den_zustand() -> None:
    m = Messung(name="M1", einstellungsdatei="a.set", parameter={"fft.linien": 800})
    assert messung_definition(m) == messung_definition(
        Messung(
            name="M1",
            einstellungsdatei="a.set",
            parameter={"fft.linien": 800},
            id=m.id,
        )
    )
    anders = Messung(name="M1", einstellungsdatei="a.set", parameter={"fft.linien": 1600}, id=m.id)
    assert messung_definition(m) != messung_definition(anders)


# --- Wiederholungsgrenze ----------------------------------------------------------------------


def test_wiederholbare_arten_sind_die_ueberspringbaren_ohne_vorpruefung() -> None:
    assert {FehlerArt.GERAET, FehlerArt.ZEITLIMIT, FehlerArt.KEINE_DATEI} == WIEDERHOLBAR_SKRIPT
    assert not WIEDERHOLBAR_SKRIPT & IMMER_ANHALTEN
    assert MAX_WIEDERHOLUNGEN_SKRIPT == 2


@pytest.mark.parametrize("art", [a.value for a in FehlerArt])
@pytest.mark.parametrize("versuch", [1, 2, 3, 4])
def test_wiederholung_erlaubt_tabelle(art: str, versuch: int) -> None:
    erlaubt = FehlerArt(art) in WIEDERHOLBAR_SKRIPT and versuch <= 2
    assert wiederholung_erlaubt(art, versuch) is erlaubt


@pytest.mark.parametrize(("art", "versuch"), [(None, 1), ("geraet", 0), ("unbekannt", 1)])
def test_wiederholung_unbekanntes_ist_nicht_erlaubt(art: str | None, versuch: int) -> None:
    assert wiederholung_erlaubt(art, versuch) is False
