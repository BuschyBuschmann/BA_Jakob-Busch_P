"""Adressbuchdatei (R-025): strenge Prüfung, SHA-256, Namenswahl, keine Adressen in Fehlern."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from benachrichtigung_hilfen import ADRESSE_DANIEL, buch

from ldv_automation.benachrichtigung import AdressbuchFehler, lade_adressbuch, pruefe_adressbuch

BEISPIEL = Path(__file__).resolve().parents[2] / "konfig" / "beispiel_benachrichtigung.json"
GUELTIG: dict[str, Any] = {
    "art": "ldv-benachrichtigung",
    "schema_version": 1,
    "adressbuch": {"Daniel": {"outlook": ADRESSE_DANIEL}},
    "standard": ["Daniel"],
}


def _mit(**aenderung: Any) -> dict[str, Any]:
    return {**GUELTIG, **aenderung}


def test_beispieldatei_ist_gueltig_und_enthaelt_nur_platzhalter() -> None:
    text = BEISPIEL.read_text(encoding="utf-8")
    b = lade_adressbuch(BEISPIEL)
    assert (
        b.standard == ("Daniel", "Florian")
        and b.sha256 == hashlib.sha256(text.encode("utf-8")).hexdigest()
    )
    adressen = [a for e in b.eintraege.values() for a in e.kennungen.values()]
    assert adressen and all(a.endswith("@example.invalid") for a in adressen)


def test_datei_wird_geladen_und_sha_gemerkt(tmp_path: Path) -> None:
    pfad = tmp_path / "benachrichtigung.json"
    roh = json.dumps(GUELTIG).encode("utf-8")
    pfad.write_bytes(roh)
    b = lade_adressbuch(pfad)
    assert b.namen == ("Daniel",) and b.sha256 == hashlib.sha256(roh).hexdigest()
    assert b.eintraege["Daniel"].kennungen["outlook"] == ADRESSE_DANIEL


def test_empfaenger_nach_namen_reihenfolge_erhalten_und_ohne_doppelte() -> None:
    namen = [e.name for e in buch().empfaenger(["Florian", "Daniel", "Florian"])]
    assert namen == ["Florian", "Daniel"]
    assert buch().empfaenger([]) == ()


@pytest.mark.parametrize("name", ["Unbekannt", "eigene@example.invalid", "", "daniel"])
def test_unbekannter_name_ist_ein_valueerror_keine_freie_adresse(name: str) -> None:
    with pytest.raises(ValueError, match="Unbekannter Empfänger"):
        buch().empfaenger(["Daniel", name])


@pytest.mark.parametrize(
    ("daten", "teil"),
    [
        ([], r"\$: JSON-Objekt"),
        (_mit(extra=1), "unbekannte Schlüssel"),
        (_mit(art="x"), r"\$.art"),
        (_mit(schema_version=2), "schema_version"),
        (_mit(schema_version=True), "schema_version"),
        (_mit(adressbuch={}), r"\$.adressbuch"),
        (_mit(adressbuch=[]), r"\$.adressbuch"),
        (_mit(adressbuch={" Daniel": {"outlook": ADRESSE_DANIEL}}), "Namen"),
        (_mit(adressbuch={"": {"outlook": ADRESSE_DANIEL}}), "Namen"),
        (_mit(adressbuch={"Daniel": {}}), r"adressbuch.Daniel"),
        (_mit(adressbuch={"Daniel": "x"}), r"adressbuch.Daniel"),
        (_mit(adressbuch={"Daniel": {"outlook": 5}}), "gültige E-Mail-Adresse"),
        (_mit(adressbuch={"Daniel": {"outlook": "ohne-at"}}), "gültige E-Mail-Adresse"),
        (_mit(adressbuch={"Daniel": {"outlook": "a@b"}}), "gültige E-Mail-Adresse"),
        (_mit(adressbuch={"Daniel": {"outlook": "a b@example.invalid"}}), "gültige"),
        (
            _mit(adressbuch={"Daniel": {"outlook": "a@example.invalid, b@example.invalid"}}),
            "gültige",
        ),
        (_mit(adressbuch={"Daniel": {"outlook": "a@example.invalid\r\nBcc: x"}}), "gültige"),
        (_mit(adressbuch={"Daniel": {"outlook": "a@" + "x" * 300 + ".invalid"}}), "gültige"),
        (_mit(standard="Daniel"), r"\$.standard"),
        (_mit(standard=[1]), r"\$.standard"),
        (_mit(standard=["Niemand"]), "nicht im Adressbuch"),
    ],
)
def test_strenge_pruefung(daten: object, teil: str) -> None:
    with pytest.raises(AdressbuchFehler, match=teil) as fehler:
        pruefe_adressbuch(daten)
    assert "example.invalid" not in str(fehler.value)  # Fehlertexte nennen nie eine Adresse


def test_fehlender_schluessel_standard_bedeutet_niemand() -> None:
    daten = dict(GUELTIG)
    del daten["standard"]
    assert pruefe_adressbuch(daten).standard == ()


def test_dateifehler_nennen_pfad_aber_keine_adresse(tmp_path: Path) -> None:
    with pytest.raises(AdressbuchFehler, match="nicht lesbar"):
        lade_adressbuch(tmp_path / "fehlt.json")
    kaputt = tmp_path / "kaputt.json"
    kaputt.write_text('{"art": "ldv-benachrichtigung", ' + ADRESSE_DANIEL, encoding="utf-8")
    with pytest.raises(AdressbuchFehler, match="kein gültiges JSON") as fehler:
        lade_adressbuch(kaputt)
    assert ADRESSE_DANIEL not in str(fehler.value)
    binaer = tmp_path / "binaer.json"
    binaer.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(AdressbuchFehler, match="kein gültiges JSON"):
        lade_adressbuch(binaer)
    ungueltig = tmp_path / "ungueltig.json"
    ungueltig.write_text(json.dumps(_mit(standard=["X"])), encoding="utf-8")
    with pytest.raises(AdressbuchFehler, match=r"ungueltig\.json"):
        lade_adressbuch(ungueltig)
