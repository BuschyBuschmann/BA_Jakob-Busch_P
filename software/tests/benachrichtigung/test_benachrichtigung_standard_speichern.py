"""A6-2 Teil 1: Standard speichern (nur ``standard``, atomar, SHA-geschützt, ohne Adressen)."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from benachrichtigung_hilfen import ADRESSE_ANNA, ADRESSE_DANIEL, ADRESSE_FLORIAN, buch

from ldv_automation.benachrichtigung import (
    AdressbuchFehler,
    Benachrichtiger,
    MailAttrappe,
    lade_adressbuch,
    speichere_standard,
)

ADRESSEN = (ADRESSE_DANIEL, ADRESSE_FLORIAN, ADRESSE_ANNA)
# Bewusst eigenwillig formatiert (Einrückung 4, CRLF, Umlaut, Reihenfolge der Schlüssel).
TEXT = (
    "{\r\n"
    '    "art": "ldv-benachrichtigung",\r\n'
    '    "schema_version": 1,\r\n'
    '    "adressbuch": {\r\n'
    f'        "Daniel": {{"outlook": "{ADRESSE_DANIEL}"}},\r\n'
    f'        "Florian": {{"outlook": "{ADRESSE_FLORIAN}"}},\r\n'
    f'        "Änne": {{"outlook": "{ADRESSE_ANNA}"}}\r\n'
    "    },\r\n"
    '    "standard": ["Daniel", "Florian"]\r\n'
    "}\r\n"
)


def _datei(tmp_path: Path, text: str = TEXT) -> Path:
    pfad = tmp_path / "benachrichtigung.json"
    pfad.write_bytes(text.encode("utf-8"))
    return pfad


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _ohne_standard(pfad: Path) -> dict[str, Any]:
    daten: dict[str, Any] = json.loads(pfad.read_text(encoding="utf-8"))
    daten.pop("standard", None)
    return daten


def test_nur_standard_aendert_sich_alles_andere_ist_byte_gleich(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    vorher = pfad.read_bytes()
    sha = speichere_standard(pfad, ["Änne", "Daniel"], erwartet_sha256=_sha(pfad))
    nachher = pfad.read_bytes()
    erwartet = vorher.replace(
        b'["Daniel", "Florian"]',
        '["Änne", "Daniel"]'.encode(),  # Umlaut als UTF-8, nicht \u
    )
    assert nachher == erwartet
    assert sha == hashlib.sha256(nachher).hexdigest()
    buch = lade_adressbuch(pfad)
    assert buch.standard == ("Änne", "Daniel") and buch.sha256 == sha
    assert buch.eintraege["Daniel"].kennungen["outlook"] == ADRESSE_DANIEL
    assert buch.eintraege["Änne"].kennungen["outlook"] == ADRESSE_ANNA


def test_adressen_art_und_schema_sind_inhaltlich_unveraendert(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    vorher = _ohne_standard(pfad)
    speichere_standard(pfad, ["Florian"], erwartet_sha256=_sha(pfad))
    assert _ohne_standard(pfad) == vorher
    assert vorher["art"] == "ldv-benachrichtigung" and vorher["schema_version"] == 1


def test_unveraenderte_wahl_schreibt_nichts_und_bleibt_byte_gleich(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    vorher = pfad.read_bytes()
    mtime = pfad.stat().st_mtime_ns
    sha = speichere_standard(pfad, ["Daniel", "Florian"], erwartet_sha256=_sha(pfad))
    assert pfad.read_bytes() == vorher and pfad.stat().st_mtime_ns == mtime
    assert sha == hashlib.sha256(vorher).hexdigest()


def test_leere_wahl_wird_als_leere_liste_gespeichert(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    speichere_standard(pfad, [], erwartet_sha256=_sha(pfad))
    assert lade_adressbuch(pfad).standard == ()
    assert b'"standard": []' in pfad.read_bytes()


def test_fehlender_schluessel_standard_wird_ergaenzt(tmp_path: Path) -> None:
    pfad = _datei(tmp_path, TEXT.replace(',\r\n    "standard": ["Daniel", "Florian"]', ""))
    assert b"standard" not in pfad.read_bytes()
    vorher = _ohne_standard(pfad)
    speichere_standard(pfad, ["Daniel"], erwartet_sha256=_sha(pfad))
    assert lade_adressbuch(pfad).standard == ("Daniel",)
    assert _ohne_standard(pfad) == vorher


def test_doppelte_namen_werden_zusammengefasst_reihenfolge_bleibt(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    speichere_standard(pfad, ["Florian", "Daniel", "Florian"], erwartet_sha256=_sha(pfad))
    assert lade_adressbuch(pfad).standard == ("Florian", "Daniel")


def test_unbekannter_name_ist_fehler_und_datei_bleibt_unveraendert(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    vorher = pfad.read_bytes()
    with pytest.raises(AdressbuchFehler, match="unbekannter Name"):
        speichere_standard(pfad, ["Daniel", "Nobody"], erwartet_sha256=_sha(pfad))
    assert pfad.read_bytes() == vorher
    assert [p.name for p in tmp_path.iterdir()] == ["benachrichtigung.json"]  # keine Temp-Reste


def test_geaenderte_datei_wird_nicht_ueberschrieben(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    sha_beim_laden = _sha(pfad)
    fremd = TEXT.replace('"Florian"]', '"Florian", "Änne"]').encode("utf-8")  # fremde Änderung
    assert fremd != pfad.read_bytes()
    pfad.write_bytes(fremd)
    with pytest.raises(AdressbuchFehler, match="geändert"):
        speichere_standard(pfad, ["Florian"], erwartet_sha256=sha_beim_laden)
    assert pfad.read_bytes() == fremd
    assert [p.name for p in tmp_path.iterdir()] == ["benachrichtigung.json"]


def test_aenderung_waehrend_des_schreibens_wird_nicht_ueberschrieben(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pfad = _datei(tmp_path)
    fremd = TEXT.replace('"Florian"]', '"Florian", "Änne"]').encode("utf-8")
    echt_fsync = os.fsync

    def fsync_und_fremd(fd: int) -> None:
        echt_fsync(fd)
        pfad.write_bytes(fremd)  # ein anderer Prozess schreibt zwischen Prüfung und Ersetzen

    monkeypatch.setattr(os, "fsync", fsync_und_fremd)
    with pytest.raises(AdressbuchFehler, match="während des Speicherns geändert"):
        speichere_standard(pfad, ["Florian"], erwartet_sha256=_sha(pfad))
    assert pfad.read_bytes() == fremd
    assert [p.name for p in tmp_path.iterdir()] == ["benachrichtigung.json"]


@pytest.mark.parametrize("ort", ["fsync", "replace"])
def test_abbruch_beim_schreiben_laesst_das_original_intakt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ort: str
) -> None:
    pfad = _datei(tmp_path)
    vorher = pfad.read_bytes()

    def kaputt(*_a: object, **_k: object) -> None:
        raise OSError(28, f"No space left on device: {ADRESSE_DANIEL}")

    monkeypatch.setattr(os, ort, kaputt)
    with pytest.raises(AdressbuchFehler, match="nicht gespeichert") as fehler:
        speichere_standard(pfad, ["Florian"], erwartet_sha256=_sha(pfad))
    assert pfad.read_bytes() == vorher
    assert [p.name for p in tmp_path.iterdir()] == ["benachrichtigung.json"]
    assert not any(a in str(fehler.value) for a in ADRESSEN)


def test_fehlende_datei_ist_ein_fehler_ohne_adresse(tmp_path: Path) -> None:
    with pytest.raises(AdressbuchFehler, match="nicht lesbar"):
        speichere_standard(tmp_path / "fehlt.json", ["Daniel"], erwartet_sha256="00" * 32)


def test_nicht_schreibbarer_ordner_ist_ein_fehler_und_original_intakt(tmp_path: Path) -> None:
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("als root sind Ordnerrechte wirkungslos")
    ordner = tmp_path / "ro"
    ordner.mkdir()
    pfad = _datei(ordner)
    vorher = pfad.read_bytes()
    ordner.chmod(0o500)
    try:
        with pytest.raises(AdressbuchFehler, match="nicht gespeichert"):
            speichere_standard(pfad, ["Florian"], erwartet_sha256=_sha(pfad))
    finally:
        ordner.chmod(0o700)
    assert pfad.read_bytes() == vorher


def test_ungueltige_datei_wird_nicht_angefasst(tmp_path: Path) -> None:
    kaputt = _datei(tmp_path, '{"art": "x"}')
    vorher = kaputt.read_bytes()
    with pytest.raises(AdressbuchFehler):
        speichere_standard(kaputt, ["Daniel"], erwartet_sha256=_sha(kaputt))
    assert kaputt.read_bytes() == vorher
    kaputt.write_bytes(b"{nicht json")
    with pytest.raises(AdressbuchFehler, match="kein gültiges JSON"):
        speichere_standard(kaputt, ["Daniel"], erwartet_sha256=_sha(kaputt))


def test_fehlertexte_enthalten_nie_eine_adresse(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    texte: list[str] = []
    aufrufe: list[Callable[[], str]] = [
        lambda: speichere_standard(pfad, ["Nobody"], erwartet_sha256=_sha(pfad)),
        lambda: speichere_standard(pfad, ["Daniel"], erwartet_sha256="00" * 32),
        lambda: speichere_standard(tmp_path / "x.json", ["Daniel"], erwartet_sha256="00" * 32),
    ]
    for aufruf in aufrufe:
        with pytest.raises(AdressbuchFehler) as fehler:
            aufruf()
        texte.append(str(fehler.value))
    assert len(texte) == 3
    assert not any(a in t for a in ADRESSEN for t in texte)
    assert not any("@" in t for t in texte)


# --- Benachrichtiger ---------------------------------------------------------------------------


def _benachrichtiger(pfad: Path) -> Benachrichtiger:
    return Benachrichtiger([MailAttrappe("outlook")], lade_adressbuch(pfad), frist_s=5)


def test_benachrichtiger_speichert_nur_auf_ausdruecklichen_aufruf(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    vorher = pfad.read_bytes()
    b = _benachrichtiger(pfad)
    b.waehle("Änne")
    b.waehle_keine()
    b.waehle("Florian")
    b.waehle_standard()
    b.waehle("Änne")
    assert pfad.read_bytes() == vorher  # waehle* schreibt nie
    assert list(b.standard_namen) == ["Daniel", "Florian"]
    b.speichere_standard()
    assert lade_adressbuch(pfad).standard == ("Änne",)
    assert list(b.standard_namen) == ["Änne"] and list(b.empfaenger_namen) == ["Änne"]
    assert b.adressbuch.sha256 == _sha(pfad)
    # zweites Speichern mit neuem Stand (SHA wurde im Speicher nachgeführt)
    b.waehle("Daniel", "Florian")
    b.speichere_standard()
    assert lade_adressbuch(pfad).standard == ("Daniel", "Florian")
    b.schliesse(0.1)


def test_benachrichtiger_speichert_nicht_bei_geaenderter_datei_wahl_bleibt(
    tmp_path: Path,
) -> None:
    pfad = _datei(tmp_path)
    b = _benachrichtiger(pfad)
    b.waehle("Änne")
    fremd = pfad.read_bytes() + b"\r\n"
    pfad.write_bytes(fremd)
    with pytest.raises(AdressbuchFehler, match="geändert"):
        b.speichere_standard()
    assert pfad.read_bytes() == fremd
    assert b.empfaenger_namen == ("Änne",) and b.standard_namen == ("Daniel", "Florian")
    b.schliesse(0.1)


def test_benachrichtiger_ohne_datei_speichert_nicht() -> None:
    b = Benachrichtiger([MailAttrappe("outlook")], buch(), frist_s=5)
    with pytest.raises(AdressbuchFehler, match="nicht aus einer Datei"):
        b.speichere_standard()
    b.schliesse(0.1)


def test_pfad_steht_nicht_im_protokoll_info(tmp_path: Path) -> None:
    pfad = _datei(tmp_path)
    b = _benachrichtiger(pfad)
    assert str(pfad) not in json.dumps(b.protokoll_info())
    assert b.adressbuch.pfad == pfad
    b.schliesse(0.1)


def test_symlink_bleibt_erhalten_und_das_ziel_wird_ersetzt(tmp_path: Path) -> None:
    ziel_ordner = tmp_path / "echt"
    ziel_ordner.mkdir()
    ziel = _datei(ziel_ordner)
    link = tmp_path / "benachrichtigung.json"
    try:
        link.symlink_to(ziel)
    except OSError:
        pytest.skip("Symlinks nicht verfügbar")
    speichere_standard(link, ["Florian"], erwartet_sha256=_sha(link))
    assert link.is_symlink() and link.resolve() == ziel.resolve()
    assert lade_adressbuch(ziel).standard == ("Florian",)
    assert sorted(p.name for p in ziel_ordner.iterdir()) == ["benachrichtigung.json"]
