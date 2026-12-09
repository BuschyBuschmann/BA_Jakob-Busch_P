"""M4b Schritt 1: Fehlertyp ``EinstellungenGesperrtFehler`` am COM-Adapter und Richtlinie.

Der Fehlertext stammt aus den Messrechnerprotokollen 2026-11-23 (T6_Linien); der COM-Fake ist
erfunden (kein Gerätewert). Ob PSV bei offenem Dialog auch Lesen oder ``Settings.Load`` sperrt,
ist am Gerät ungeprüft.
"""

from __future__ import annotations

import contextlib

import pytest
from fake_psv_com import FakeBindung, FakeComError, Welt, baue_psv

from ldv_automation.ablauf.einstellungen import lesbare_schluessel
from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG
from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.geraet.schnittstelle import (
    EinstellungenGesperrtFehler,
    EinstellungsFehler,
    GeraeteFehler,
    GeraetNichtBereitFehler,
    VerweigertFehler,
    ist_einstellungen_gesperrt_text,
)

WURZEL = "/messdaten"
SET = "/vorlagen/basis.set"
BELEGTER_TEXT = (
    "Die Einstellungen der Datenerfassung sind gesperrt und können nicht verändert werden."
)


def _geraet(art: ComBetriebsart = ComBetriebsart.MESSEN) -> tuple[PsvComGeraet, Welt]:
    welt = Welt()
    welt.dateien.add(SET)
    geraet = PsvComGeraet(
        FakeBindung(baue_psv(welt)),
        ComKonfiguration(
            betriebsart=art,
            messdaten_wurzel=WURZEL,
            existiert=lambda p: p in welt.dateien,
        ),
    )
    geraet.verbinde()
    return geraet, welt


def test_text_erkennung() -> None:
    assert ist_einstellungen_gesperrt_text(BELEGTER_TEXT)
    assert ist_einstellungen_gesperrt_text("DIE EINSTELLUNGEN DER DATENERFASSUNG SIND GESPERRT")
    assert not ist_einstellungen_gesperrt_text("Einstellungen gesperrt (eine fremde Messung läuft)")
    assert not ist_einstellungen_gesperrt_text(None)
    assert not ist_einstellungen_gesperrt_text("")


def test_com_fehler_mit_belegtem_text_wird_einstellungen_gesperrt_fehler() -> None:
    geraet, welt = _geraet()
    welt.fehler[("Settings", "Load")] = FakeComError(BELEGTER_TEXT, hresult=-2147352567)
    with pytest.raises(EinstellungenGesperrtFehler) as info:
        geraet.lade_einstellungen(SET)
    fehler = info.value
    assert isinstance(fehler, GeraetNichtBereitFehler)  # abwärtskompatibel
    assert fehler.methode == "Settings.Load"
    assert fehler.hresult == -2147352567
    assert fehler.text == BELEGTER_TEXT
    assert fehler.excepinfo == BELEGTER_TEXT


def test_speichern_mit_gesperrtem_text_ebenfalls() -> None:
    geraet, welt = _geraet()
    welt.fehler[("Settings", "Save")] = FakeComError(BELEGTER_TEXT)
    with pytest.raises(EinstellungenGesperrtFehler):
        geraet.speichere_einstellungen(f"{WURZEL}/a.set")


def test_anderer_com_fehler_bleibt_allgemeiner_geraetefehler() -> None:
    geraet, welt = _geraet()
    welt.fehler[("Settings", "Load")] = FakeComError("Die Datei passt nicht.")
    with pytest.raises(GeraeteFehler) as info:
        geraet.lade_einstellungen(SET)
    assert type(info.value) is GeraeteFehler


@pytest.mark.parametrize("art", [ComBetriebsart.NUR_LESEN, ComBetriebsart.MESSEN])
def test_lesen_aller_lesbaren_katalogschluessel_braucht_keine_neue_freigabe(
    art: ComBetriebsart,
) -> None:
    """Lesen läuft durch Whitelist/Richtlinie ohne Verweigerung (M4b: keine Erweiterung nötig)."""
    geraet, _ = _geraet(art)
    stufen = geraet.lies_geraetestufen()
    schluessel, _specs = lesbare_schluessel(EINSTELLUNGSKATALOG, stufen)
    assert schluessel
    # Fehler je Feld (z. B. Vibrometerweg aus) sind keine Richtlinienverweigerung
    with contextlib.suppress(EinstellungsFehler):
        geraet.lies_parameter(tuple(schluessel))
    assert geraet.aufrufe_anzahl() > 0
    assert geraet.verweigerungen() == ()


def test_s2_und_s9_laufen_ohne_neue_freigabe_durch_die_richtlinie() -> None:
    geraet, welt = _geraet()
    geraet.lade_einstellungen(SET)
    geraet.speichere_einstellungen(f"{WURZEL}/neu.set")
    assert geraet.verweigerungen() == ()
    assert f"{WURZEL}/neu.set" in welt.dateien
    # S9 bleibt fail-closed: außerhalb der Wurzel und bei vorhandener Datei verweigert
    with pytest.raises(VerweigertFehler):
        geraet.speichere_einstellungen("/anderswo/x.set")
    with pytest.raises(VerweigertFehler):
        geraet.speichere_einstellungen(f"{WURZEL}/neu.set")
