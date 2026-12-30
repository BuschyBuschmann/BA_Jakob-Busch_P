"""Ablage, Versionsermittlung und Messprotokoll-Schema."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from ldv_automation import __version__
from ldv_automation.domaene.dateiname import MAX_DATEINAME, pruefe_dateiname
from ldv_automation.geraet.schnittstelle import (
    Abgleich2D,
    Abgleich3D,
    AbgleichStand,
    EinstellungsStand,
    GeraeteFehler,
)
from ldv_automation.protokoll.ablage import (
    ENDUNG_MESSDATEI,
    dateibasis,
    haenge_an,
    in_messreihenfolge,
    lege_durchgangsordner,
    schreibe_neu,
    sha256_datei,
    sicherer_name,
    standard_grundname,
)
from ldv_automation.protokoll.messprotokoll import (
    PFLICHTFELDER,
    Ereignisprotokoll,
    abgleich_zu_dict,
    einstellungsstand_zu_dict,
    fehlende_pflichtfelder,
    fehler_zu_dict,
    frequenzachse_zu_dict,
    schreibe_messprotokoll,
    zeitstempel,
)
from ldv_automation.protokoll.version import (
    BUILD_INFO_DATEI,
    Befehlsausfuehrer,
    ermittle_build_info,
)

HASH = "89abcdef0123456789abcdef0123456789abcdef"
MEZ = timezone(timedelta(hours=1))

# --- ablage ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "erwartet"),
    [
        ("Platte oben", "Platte_oben"),
        ("Übergröße/ß", "Uebergroesse_ss"),
        ("  a..b  ", "a_b"),
        ("é-1", "e-1"),
    ],
)
def test_sicherer_name(name: str, erwartet: str) -> None:
    assert sicherer_name(name) == erwartet


def test_sicherer_name_leer_und_laenge() -> None:
    with pytest.raises(ValueError):
        sicherer_name("///")
    assert len(sicherer_name("x" * 200)) == 60


def test_durchgangsordner_wird_nie_wiederverwendet(tmp_path: Path) -> None:
    zeit = datetime(2026, 11, 2, 9, 5, 7, tzinfo=MEZ)
    erster = lege_durchgangsordner(tmp_path, "Lauf", zeit)
    zweiter = lege_durchgangsordner(tmp_path, "Lauf", zeit)
    assert erster.name == "2026-11-02_090507_Lauf"
    assert zweiter.name == "2026-11-02_090507_Lauf_2"
    with pytest.raises(FileNotFoundError):
        lege_durchgangsordner(tmp_path / "fehlt", "Lauf", zeit)


def test_dateibasis() -> None:
    assert dateibasis("Platte", 1) == "Platte"
    assert dateibasis("Platte", 2) == "Platte_v2"
    with pytest.raises(ValueError):
        dateibasis("P", 0)
    with pytest.raises(ValueError):
        dateibasis("", 1)


def test_pruefe_dateiname_nimmt_den_namen_genau_so() -> None:
    assert pruefe_dateiname("Platte oben_2 (v1)") == "Platte oben_2 (v1)"
    assert pruefe_dateiname("  Äpfel-1.5  ") == "Äpfel-1.5"
    assert pruefe_dateiname("Messung.SVD") == "Messung"
    assert ENDUNG_MESSDATEI == ".svd"  # dieselbe Endung wie die Regeln der Domäne
    assert pruefe_dateiname("A" * MAX_DATEINAME) == "A" * MAX_DATEINAME


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        ".svd",
        "a/b",
        "a\\b",
        "C:x",
        "../x",
        "a*b",
        'a"b',
        "a<b",
        "a|b",
        "a?b",
        "a\nb",
        "ende.",
        "A" * (MAX_DATEINAME + 1),
        "CON",
        "nul",
        "Com1",
        "LPT9.txt",
        "aux.svd",
        "COM¹",
        "lpt²",
        "LPT³.txt",
    ],
)
def test_pruefe_dateiname_weist_ab(text: str) -> None:
    with pytest.raises(ValueError):
        pruefe_dateiname(text)


def test_pruefe_dateiname_nfc_normalisiert_zerlegte_akzente() -> None:
    zerlegt = "Pru\u0308fling"  # u + kombinierendes Trema
    assert pruefe_dateiname(zerlegt) == "Pr\u00fcfling"


def _schreibe_protokoll(ordner: Path, grund: str, start: str | None) -> None:
    daten: dict[str, object] = {} if start is None else {"zeit_start": {"utc": start}}
    (ordner / f"{grund}.protokoll.json").write_text(json.dumps(daten), encoding="utf-8")
    (ordner / f"{grund}.svd").write_bytes(b"x")


def test_in_messreihenfolge_nach_startzeit_nicht_nach_alphabet(tmp_path: Path) -> None:
    _schreibe_protokoll(tmp_path, "B", "2026-12-11T09:00:00+00:00")
    _schreibe_protokoll(tmp_path, "A", "2026-12-11T09:05:00+00:00")
    _schreibe_protokoll(tmp_path, "A_v2", "2026-12-11T09:10:00+00:00")
    protokolle, dateien = in_messreihenfolge(tmp_path)
    assert [p.name for p in protokolle] == [
        "B.protokoll.json",
        "A.protokoll.json",
        "A_v2.protokoll.json",
    ]
    assert [p.name for p in dateien] == ["B.svd", "A.svd", "A_v2.svd"]


def test_in_messreihenfolge_zaehler_ab_10_und_gleiche_startzeit(tmp_path: Path) -> None:
    gleich = "2026-12-11T09:00:00+00:00"
    for n in (10, 2, 1):
        _schreibe_protokoll(tmp_path, f"T_{n}", gleich)
    (tmp_path / "Waise.svd").write_bytes(b"x")
    _schreibe_protokoll(tmp_path, "Kaputt", None)
    protokolle, dateien = in_messreihenfolge(tmp_path)
    assert [p.name for p in protokolle] == [
        "T_1.protokoll.json",
        "T_2.protokoll.json",
        "T_10.protokoll.json",
        "Kaputt.protokoll.json",
    ]
    assert [p.name for p in dateien] == [
        "T_1.svd",
        "T_2.svd",
        "T_10.svd",
        "Kaputt.svd",
        "Waise.svd",
    ]


def test_standard_grundname_zaehlt_bei_kollision(tmp_path: Path) -> None:
    belegt: set[str] = set()
    tag = date(2026, 12, 11)
    namen = []
    for _ in range(3):
        name = standard_grundname(tag, lambda n: n in belegt)
        belegt.add(name)
        namen.append(name)
    assert namen == [
        "2026-12-11_Messergebnis",
        "2026-12-11_Messergebnis_2",
        "2026-12-11_Messergebnis_3",
    ]
    with pytest.raises(RuntimeError):
        standard_grundname(tag, lambda _n: True)


def test_schreiben_ohne_ueberschreiben(tmp_path: Path) -> None:
    pfad = tmp_path / "a.txt"
    schreibe_neu(pfad, "eins")
    with pytest.raises(FileExistsError):
        schreibe_neu(pfad, "zwei")
    assert pfad.read_text("utf-8") == "eins"
    haenge_an(pfad, "-x")
    assert pfad.read_text("utf-8") == "eins-x\n"
    with pytest.raises(ValueError):
        haenge_an(pfad, "a\nb")


def test_sha256_gegen_hashlib_und_bekannten_wert(tmp_path: Path) -> None:
    pfad = tmp_path / "abc"
    pfad.write_bytes(b"abc")
    # FIPS 180-2, Anhang B.1: SHA-256("abc")
    assert sha256_datei(pfad) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    gross = tmp_path / "gross"
    daten = bytes(range(256)) * 10_000
    gross.write_bytes(daten)
    assert sha256_datei(gross) == hashlib.sha256(daten).hexdigest()


# --- version --------------------------------------------------------------------------


def _ausfuehrer(antworten: dict[str, str | Exception]) -> Befehlsausfuehrer:
    """Antworten je Unterbefehl; ohne Angabe ist das Paket im Repository versioniert."""

    def ausfuehren(befehl: Sequence[str], ordner: Path) -> str:
        antwort = {"ls-files": "__init__.py\n", **antworten}[befehl[1]]
        if isinstance(antwort, Exception):
            raise antwort
        return antwort

    return ausfuehren


def test_version_aus_git(tmp_path: Path) -> None:
    info = ermittle_build_info(
        paketordner=tmp_path,
        ausfuehren=_ausfuehrer({"rev-parse": HASH + "\n", "status": " M datei.py\n"}),
    )
    assert (info.git_hash, info.git_dirty, info.quelle) == (HASH, True, "git")
    assert info.paket_version == __version__
    sauber = ermittle_build_info(
        paketordner=tmp_path,
        ausfuehren=_ausfuehrer({"rev-parse": HASH, "status": ""}),
    )
    assert sauber.git_dirty is False


def test_version_aus_build_info(tmp_path: Path) -> None:
    (tmp_path / BUILD_INFO_DATEI).write_text(
        json.dumps({"git_hash": HASH, "git_dirty": False}), "utf-8"
    )
    info = ermittle_build_info(
        paketordner=tmp_path,
        ausfuehren=_ausfuehrer({"rev-parse": OSError("kein git"), "status": ""}),
    )
    assert (info.git_hash, info.git_dirty, info.quelle) == (HASH, False, "build_info")


@pytest.mark.parametrize(
    ("inhalt", "teil"),
    [
        (None, "fehlt"),
        ("{kaputt", "nicht lesbar"),
        (json.dumps({"git_hash": "zu-kurz"}), "ohne gültigen"),
        (json.dumps([1]), "ohne gültigen"),
    ],
)
def test_version_ohne_quelle_nennt_grund(tmp_path: Path, inhalt: str | None, teil: str) -> None:
    if inhalt is not None:
        (tmp_path / BUILD_INFO_DATEI).write_text(inhalt, "utf-8")
    info = ermittle_build_info(
        paketordner=tmp_path,
        ausfuehren=_ausfuehrer({"ls-files": subprocess.CalledProcessError(128, "git")}),
    )
    assert info.git_hash is None and info.quelle == "keine"
    assert info.grund is not None and teil in info.grund and "git nicht verfügbar" in info.grund


def test_version_git_mit_ungueltigem_hash(tmp_path: Path) -> None:
    info = ermittle_build_info(
        paketordner=tmp_path,
        ausfuehren=_ausfuehrer({"rev-parse": "HEAD", "status": ""}),
    )
    assert info.git_hash is None
    assert info.grund is not None and "keinen gültigen Hash" in info.grund


def test_eingebauter_hash_gilt_vor_einem_fremden_git_repo_um_die_venv(tmp_path: Path) -> None:
    """Die venv liegt in einem fremden Repo: dessen Hash gehört nicht zu dieser Software."""
    fremd = _ausfuehrer({"ls-files": "", "rev-parse": "e" * 40 + "\n", "status": " M x.py\n"})
    ohne = ermittle_build_info(paketordner=tmp_path, ausfuehren=fremd)
    assert ohne.git_hash is None and ohne.quelle == "keine"  # fail-closed statt falscher Hash
    assert ohne.grund is not None and "fremden Git" in ohne.grund
    (tmp_path / BUILD_INFO_DATEI).write_text(
        json.dumps({"git_hash": HASH, "git_dirty": False}), "utf-8"
    )
    info = ermittle_build_info(paketordner=tmp_path, ausfuehren=fremd)
    assert (info.git_hash, info.git_dirty, info.quelle) == (HASH, False, "build_info")


@pytest.mark.skipif(shutil.which("git") is None, reason="git fehlt")
def test_fremdes_repo_mit_echtem_git(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        kopf = ("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid")
        kein_signieren = ("-c", "commit.gpgsign=false")
        subprocess.run(
            [*kopf, *kein_signieren, *args], cwd=tmp_path, check=True, capture_output=True
        )

    git("init", "-q")
    (tmp_path / "fremd.txt").write_text("x", "utf-8")
    git("add", "fremd.txt")
    git("commit", "-q", "-m", "fremd")
    paket = tmp_path / "venv" / "ldv_automation"
    paket.mkdir(parents=True)
    (paket / "__init__.py").write_text("", "utf-8")
    assert ermittle_build_info(paketordner=paket).git_hash is None
    git("add", "venv")
    git("commit", "-q", "-m", "eigen")  # versioniert: jetzt ist es der eigene Stand
    assert ermittle_build_info(paketordner=paket).quelle == "git"


def test_version_im_echten_repository() -> None:
    info = ermittle_build_info()
    # In diesem Repository mit Git: Hash vorhanden; ohne Git: Grund vorhanden.
    assert (info.git_hash is not None) or (info.grund is not None)


# --- messprotokoll --------------------------------------------------------------------


def test_zeitstempel_lokal_und_utc() -> None:
    zeit = datetime(2026, 11, 2, 10, 0, 0, tzinfo=MEZ)
    assert zeitstempel(zeit) == {
        "lokal": "2026-11-02T10:00:00+01:00",
        "utc": "2026-11-02T09:00:00+00:00",
    }
    with pytest.raises(ValueError):
        zeitstempel(datetime(2026, 11, 2))
    assert zeitstempel(datetime(2026, 1, 1, tzinfo=UTC))["utc"].endswith("+00:00")


def test_fehler_zu_dict() -> None:
    geraet = GeraeteFehler("kaputt", methode="starte_scan", hresult=-1, excepinfo="info")
    assert fehler_zu_dict("geraet", "kaputt", geraet) == {
        "art": "geraet",
        "text": "kaputt",
        "hresult": -1,
        "excepinfo": "info",
        "methode": "starte_scan",
    }
    assert fehler_zu_dict("x", "y", ValueError())["hresult"] is None


def test_einstellungsstand_zu_dict() -> None:
    stand = EinstellungsStand(modus="Fft", gruppen={"fft": {"linien": 800}})
    assert einstellungsstand_zu_dict(stand) == {
        "modus": "Fft",
        "messpunkte_anzahl": None,
        "generator_aktiv": None,
        "generator_amplitude_v": None,
        "gruppen": {"fft": {"linien": 800}},
    }


def test_messprotokoll_schema_wird_erzwungen(tmp_path: Path) -> None:
    daten: dict[str, object] = dict.fromkeys(PFLICHTFELDER)
    daten["schema_version"] = 4
    assert fehlende_pflichtfelder(daten) == []
    pfad = tmp_path / "p.protokoll.json"
    schreibe_messprotokoll(pfad, daten)
    assert list(json.loads(pfad.read_text("utf-8"))) == list(PFLICHTFELDER)
    with pytest.raises(FileExistsError):
        schreibe_messprotokoll(pfad, daten)
    unvollstaendig = dict(daten)
    del unvollstaendig["git_hash"]
    with pytest.raises(ValueError, match="git_hash"):
        schreibe_messprotokoll(tmp_path / "b.json", unvollstaendig)
    with pytest.raises(ValueError, match="extra"):
        schreibe_messprotokoll(tmp_path / "c.json", {**daten, "extra": 1})
    with pytest.raises(ValueError, match="schema_version"):
        schreibe_messprotokoll(tmp_path / "d.json", {**daten, "schema_version": 2})


def test_ereignisprotokoll_nur_anhaengend(tmp_path: Path) -> None:
    pfad = tmp_path / "e.jsonl"
    protokoll = Ereignisprotokoll(pfad)
    zeit = datetime(2026, 11, 2, 9, 0, tzinfo=MEZ)
    protokoll.schreibe(zeit, "start", {"wert": 1})
    protokoll.schreibe(zeit, "ende", {"pfad": tmp_path})
    zeilen = [json.loads(z) for z in pfad.read_text("utf-8").splitlines()]
    assert [z["art"] for z in zeilen] == ["start", "ende"]
    assert zeilen[1]["pfad"] == str(tmp_path)
    with pytest.raises(FileExistsError):
        Ereignisprotokoll(pfad)


def _stand(fft: dict[str, object] | None) -> dict[str, object]:
    return {"modus": "Fft", "gruppen": {} if fft is None else {"fft": fft}}


def test_frequenzachse_vollstaendig() -> None:
    fa = frequenzachse_zu_dict(
        _stand(
            {
                "bandbreite_hz": 3125.0,
                "linien": 800,
                "aufloesung_hz": 3.90625,
                "end_frequenz_hz": 3125.0,
                "messzeit_s": 0.256,
            }
        )
    )
    assert fa["delta_f_psv_hz"] == 3.90625
    # 3125 / 800 = 3.90625 (exakt in float64)
    assert fa["delta_f_berechnet_hz"] == pytest.approx(3.90625, rel=1e-15)
    assert fa["f_max_bandbreite_hz"] == 3125.0 and fa["f_max_end_hz"] == 3125.0
    assert fa["linien_anzahl"] == 800 and isinstance(fa["linien_anzahl"], int)
    assert fa["blockdauer_s"] == 0.256
    assert fa["nicht_lesbar"] == {}
    assert "unbestätigt" in str(fa["hinweis"])
    assert "Zoom-FFT" in str(fa["hinweis"])  # Vorbehalt der Einheit von blockdauer_s


def test_frequenzachse_nicht_lesbar_mit_grund() -> None:
    fa = frequenzachse_zu_dict(
        _stand(
            {
                "bandbreite_hz": 3125.0,
                "linien": 800,
                "aufloesung_hz": None,
                "aufloesung_hz__fehler": "kaputt",
                "end_frequenz_hz": float("nan"),
            }
        )
    )
    assert fa["delta_f_psv_hz"] is None and "kaputt" in str(fa["nicht_lesbar"])
    assert fa["f_max_end_hz"] is None and fa["blockdauer_s"] is None
    assert fa["delta_f_berechnet_hz"] == pytest.approx(3.90625)
    assert set(fa["nicht_lesbar"]) == {"delta_f_psv_hz", "f_max_end_hz", "blockdauer_s"}  # type: ignore[call-overload]


@pytest.mark.parametrize(
    ("stand", "grund"),
    [(None, "nicht gelesen"), (_stand(None), "nicht vorhanden")],
)
def test_frequenzachse_ohne_fft(stand: dict[str, object] | None, grund: str) -> None:
    fa = frequenzachse_zu_dict(stand)
    nl = fa["nicht_lesbar"]
    assert isinstance(nl, dict) and len(nl) == 6
    assert all(grund in g for k, g in nl.items() if k != "delta_f_berechnet_hz")
    assert "nicht lesbar" in nl["delta_f_berechnet_hz"]
    assert all(fa[k] is None for k in nl)


def test_frequenzachse_ungueltige_werte() -> None:
    fa = frequenzachse_zu_dict(
        _stand({"bandbreite_hz": 0.0, "linien": 12.5, "messzeit_s": True, "end_frequenz_hz": 1e3})
    )
    assert fa["linien_anzahl"] is None and fa["blockdauer_s"] is None
    assert fa["delta_f_berechnet_hz"] is None
    assert fa["f_max_end_hz"] == 1000.0
    # Gültigkeitsregel > 0 für alle vier positiven Größen: Wert null, Grund vorhanden
    for schlecht in (0.0, -5.0):
        for schluessel, feld in (
            ("aufloesung_hz", "delta_f_psv_hz"),
            ("bandbreite_hz", "f_max_bandbreite_hz"),
            ("end_frequenz_hz", "f_max_end_hz"),
            ("messzeit_s", "blockdauer_s"),
        ):
            eingabe: dict[str, object] = {"bandbreite_hz": 100.0, "linien": 50.0}
            eingabe[schluessel] = schlecht
            fx = frequenzachse_zu_dict(_stand(eingabe))
            grund = fx["nicht_lesbar"]
            assert isinstance(grund, dict)
            assert fx[feld] is None and "nicht verwendbar" in grund[feld]
            nullfelder = {k for k, v in fx.items() if v is None}
            assert set(grund) == nullfelder
            if feld == "f_max_bandbreite_hz":
                assert fx["delta_f_berechnet_hz"] is None
    ganz = frequenzachse_zu_dict(_stand({"bandbreite_hz": 100.0, "linien": 50.0}))
    assert ganz["linien_anzahl"] == 50 and ganz["delta_f_berechnet_hz"] == 2.0
    null = frequenzachse_zu_dict(_stand({"bandbreite_hz": 100.0, "linien": 0}))
    assert null["linien_anzahl"] is None and null["delta_f_berechnet_hz"] is None


def test_frequenzachse_quotient_unterlauf_wird_null() -> None:
    """Unterlauf: 1e-300 / 1e308 ergibt 0.0 und verletzt die Regel > 0 -> null mit Grund."""
    fft: dict[str, object] = {
        "aufloesung_hz": 1.0,
        "bandbreite_hz": 1e-300,
        "end_frequenz_hz": 1.0,
        "linien": 1e308,
        "messzeit_s": 1.0,
    }
    fa = frequenzachse_zu_dict(_stand(fft))
    assert fa["f_max_bandbreite_hz"] == 1e-300  # Eingabe selbst ist > 0 und bleibt erhalten
    assert fa["delta_f_berechnet_hz"] is None
    grund = fa["nicht_lesbar"]
    assert isinstance(grund, dict)
    assert "nicht verwendbar" in grund["delta_f_berechnet_hz"]
    assert "> 0 und endlich" in grund["delta_f_berechnet_hz"]
    assert set(grund) == {"delta_f_berechnet_hz"}


# --- Feld ``abgleich`` (R-003a/b) -------------------------------------------------------------

_PRUEFUNG: dict[str, object] = {
    "modus": "aus",
    "ergebnis": "nicht_geprueft",
    "grenzen": {},
    "befunde": [],
}


def test_abgleich_steht_nach_frequenzachse_in_den_pflichtfeldern() -> None:
    assert PFLICHTFELDER.index("abgleich") == PFLICHTFELDER.index("frequenzachse") + 1
    daten: dict[str, object] = dict.fromkeys(PFLICHTFELDER)
    del daten["abgleich"]
    assert fehlende_pflichtfelder(daten) == ["abgleich"]


def test_abgleich_zu_dict_gelesen() -> None:
    stand = AbgleichStand(
        abgleich_3d=(
            Abgleich3D(
                index=0,
                gueltig=True,
                qualitaet_ist_m=0.5,
                qualitaet_soll_m=1.5,
                positionsunsicherheit_m=0.25,
                winkelunsicherheit_rad=0.125,
            ),
            Abgleich3D(index=1, nicht_lesbar={"gueltig": "weg"}),
        ),
        abgleich_2d=(Abgleich2D(index=0, gueltig=False, scankopfabstand_m=2.0),),
        anzahl_3d=2,
        anzahl_2d=1,
        nicht_lesbar={"x": "y"},
        hinweis="Zusatz",
    )
    zeit = zeitstempel(datetime(2026, 11, 11, 12, 0, tzinfo=UTC))
    d = abgleich_zu_dict(stand, None, zeit, _PRUEFUNG)
    assert d["gelesen"] is True and d["grund"] is None and d["zeit"] == zeit
    assert (d["anzahl_3d"], d["anzahl_2d"]) == (2, 1)
    assert d["abgleich_3d"] == [
        {
            "index": 0,
            "gueltig": True,
            "qualitaet_ist_m": 0.5,
            "qualitaet_soll_m": 1.5,
            "positionsunsicherheit_m": 0.25,
            "winkelunsicherheit_rad": 0.125,
            "nicht_lesbar": {},
        },
        {
            "index": 1,
            "gueltig": None,
            "qualitaet_ist_m": None,
            "qualitaet_soll_m": None,
            "positionsunsicherheit_m": None,
            "winkelunsicherheit_rad": None,
            "nicht_lesbar": {"gueltig": "weg"},
        },
    ]
    assert d["abgleich_2d"] == [
        {"index": 0, "gueltig": False, "scankopfabstand_m": 2.0, "nicht_lesbar": {}}
    ]
    assert d["nicht_lesbar"] == {"x": "y"} and d["pruefung"] == _PRUEFUNG
    assert str(d["hinweis"]).endswith("Zusatz") and "unbestätigt" in str(d["hinweis"])


def test_abgleich_zu_dict_nicht_gelesen_und_json_roundtrip() -> None:
    zeit = zeitstempel(datetime(2026, 11, 11, 12, 0, tzinfo=UTC))
    d = abgleich_zu_dict(None, "kein Leser", zeit, _PRUEFUNG)
    assert d["gelesen"] is False and d["grund"] == "kein Leser" and d["zeit"] is None
    assert d["abgleich_3d"] == [] and d["abgleich_2d"] == []
    assert d["anzahl_3d"] is None and d["nicht_lesbar"] == {}
    assert abgleich_zu_dict(None, None, None, _PRUEFUNG)["grund"] == "Abgleich nicht gelesen"
    assert json.loads(json.dumps(d)) == d


def test_abgleich_nicht_endliche_werte_werden_im_protokoll_zu_text(tmp_path: Path) -> None:
    """``json_sicher`` greift auch im Feld ``abgleich`` (Adapter liefert selbst nie NaN)."""
    stand = AbgleichStand(abgleich_3d=(Abgleich3D(index=0, qualitaet_ist_m=math.nan),), anzahl_3d=1)
    daten: dict[str, object] = dict.fromkeys(PFLICHTFELDER)
    daten["schema_version"] = 4
    daten["abgleich"] = abgleich_zu_dict(stand, None, None, _PRUEFUNG)
    pfad = tmp_path / "p.protokoll.json"
    schreibe_messprotokoll(pfad, daten)
    gelesen = json.loads(pfad.read_text("utf-8"))
    assert gelesen["abgleich"]["abgleich_3d"][0]["qualitaet_ist_m"] == "NaN"


def test_nicht_kodierbarer_text_hinterlaesst_keine_datei(tmp_path: Path) -> None:
    for schreibe in (schreibe_neu, haenge_an):
        with pytest.raises(UnicodeEncodeError):
            schreibe(tmp_path / "a.txt", "x\ud800")
        assert not (tmp_path / "a.txt").exists()
    vorhanden = tmp_path / "b.txt"
    schreibe_neu(vorhanden, "ä\n")
    haenge_an(vorhanden, "b")
    assert vorhanden.read_bytes() == "ä\nb\n".encode()
