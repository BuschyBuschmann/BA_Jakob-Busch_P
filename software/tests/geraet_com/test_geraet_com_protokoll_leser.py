"""Adapterausgabe und Protokollleser der Auswertung passen zusammen (REV-INT MINOR 1).

Der COM-Adapter (gegen den COM-Fake) schreibt den Einstellungsstand mit den Schlüsseln
``k<i>.name``, ``k<i>.aktiv`` und ``k<i>.fensterfunktion``; der Leser der Auswertung
(:func:`~ldv_automation.auswertung.annahmen_datei.lies_protokollangaben`) erwartet genau diese.
Ein Umbenennen auf einer Seite muss hier rot werden. Der Simulator nutzt ein anderes Schema
(``kanal.<i>.…``, Fenster als Text); das ist unten ausdrücklich festgehalten.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from fake_psv_com import FakeBindung, Welt, baue_psv

from ldv_automation.auswertung import annahmen_datei as ad
from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.protokoll.messprotokoll import einstellungsstand_zu_dict

SHA = "ab" * 32


def _adapterstand() -> dict[str, object]:
    welt = Welt()
    bindung = FakeBindung(baue_psv(welt), prozess=True)
    geraet = PsvComGeraet(
        bindung,
        ComKonfiguration(
            betriebsart=ComBetriebsart.MESSEN,
            messdaten_wurzel="/messdaten",
        ),
    )
    geraet.verbinde()
    return einstellungsstand_zu_dict(geraet.lies_einstellungsstand())


def _schreibe(pfad: Path, ist: Mapping[str, object], sha: str = SHA) -> Path:
    pfad.write_text(
        json.dumps({"messdatei_sha256": sha, "einstellungen_ist": ist}), encoding="utf-8"
    )
    return pfad


def test_adapterausgabe_wird_vom_leser_erkannt(tmp_path: Path) -> None:
    ist = _adapterstand()
    pfad = _schreibe(tmp_path / "a.protokoll.json", ist)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert hinweis == ""
    assert angaben is not None
    # Fake-Kanäle: „Vib 1“, „Vib 2“, beide aktiv, WindowFunction 7 (Fake-Wert)
    assert dict(angaben.fenster_codes) == {"Vib 1": 7, "Vib 2": 7}
    assert (angaben.mittelungsart, angaben.anzahl) == (2, 10)


def test_umbenanntes_fensterfeld_wird_gemeldet_statt_still_unbekannt(tmp_path: Path) -> None:
    """Passende SHA-256, aber kein erkanntes Fenster: Meldung, Angaben bleiben nutzbar."""
    ist = _adapterstand()
    kanaele = ist["gruppen"]["kanaele"]  # type: ignore[index]
    umbenannt = {k.replace("fensterfunktion", "fensterart"): v for k, v in kanaele.items()}
    ist["gruppen"]["kanaele"] = umbenannt  # type: ignore[index]
    pfad = _schreibe(tmp_path / "a.protokoll.json", ist)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert ad.HINWEIS_PROTOKOLL_OHNE_FENSTER in hinweis and "a.protokoll.json" in hinweis
    assert angaben is not None and not angaben.fenster_codes
    assert (angaben.mittelungsart, angaben.anzahl) == (2, 10)  # Rest bleibt lesbar


def test_simulatorschema_ist_anders_und_wird_gemeldet(tmp_path: Path) -> None:
    """Der Simulator schreibt ``kanal.<i>.…`` mit Fenstertext: der Leser erkennt dort nichts."""
    ist = {
        "gruppen": {
            "kanaele": {
                "kanal.0.name": "Vibrometer 3D",
                "kanal.0.aktiv": True,
                "kanal.0.fensterfunktion": "Rectangle",
            }
        }
    }
    pfad = _schreibe(tmp_path / "s.protokoll.json", ist)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is not None and not angaben.fenster_codes
    assert ad.HINWEIS_PROTOKOLL_OHNE_FENSTER in hinweis


def test_falsche_sha_bleibt_abgelehnt(tmp_path: Path) -> None:
    pfad = _schreibe(tmp_path / "a.protokoll.json", _adapterstand(), sha="cd" * 32)
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is None and ad.HINWEIS_PROTOKOLL_SHA in hinweis
