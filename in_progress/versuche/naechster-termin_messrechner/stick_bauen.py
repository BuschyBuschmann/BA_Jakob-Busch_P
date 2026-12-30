#!/usr/bin/env python3
"""Baut und prüft das Offline-Paket (Stick) für den Messrechner.

Nur Standardbibliothek, Python ab 3.11, Linux und Windows. Drei Befehle:

``bauen``
    Nur im Git-Repository, nach dem Commit. Klont den Commit in einen temporären Ordner, baut dort
    das Wheel (``uv build --wheel``) und legt es mit Werkzeugen, Konfigurationen und
    Abhängigkeits-Wheels in ``stick/`` ab. Schreibt ``STAND.txt``, ``requirements_messrechner.txt``
    und ``SHA256SUMS.txt``. Änderungen im Arbeitsbaum gelangen nicht ins Wheel.
``zusammenstellen --ziel ORDNER``
    Kopiert ``stick/`` in einen Ordner außerhalb des Repositorys (USB-Stick), ergänzt das große
    PySide6-Wheel und die Anleitungen und prüft alle Prüfsummen. Braucht weder Git noch uv.
``pruefen [ORDNER]``
    Prüft ``SHA256SUMS.txt`` (Standard: ``stick/``).

PySide6-Essentials (77 MB) liegt aus Platzgründen nicht in ``stick/wheelhouse``, sondern einmal im
Repository unter ``2026-11-02_prototyp/stick/wheelhouse``.

Aufruf (aus dem Projektstamm)::

    python in_progress/versuche/naechster-termin_messrechner/stick_bauen.py bauen
    python in_progress/versuche/naechster-termin_messrechner/stick_bauen.py zusammenstellen --ziel E:/ldv_0.4.0
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from datetime import UTC, datetime
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[2]
STICK = HIER / "stick"
PROTOTYP_WHEELS = HIER.parent / "2026-11-02_prototyp" / "stick" / "wheelhouse"
TEST_SET = HIER.parent / "2026-11-23_messrechner" / "vorlagen" / "test_5000Hz.set"
PAKET = "ldv-automation"
GROSS = "pyside6-essentials"
"""Dieses Wheel liegt nicht in ``stick/wheelhouse`` (77 MB)."""
ZIELTAGS = ("cp311-cp311-win_amd64", "cp310-abi3-win_amd64", "-none-any")
"""Dateinamensteile, die auf dem Messrechner (CPython 3.11, Windows x64) installierbar sind."""
SUMMEN = "SHA256SUMS.txt"

KOPIEN = {  # Ziel in stick/ -> Quelle im Commit (Ordner software/)
    "konfig/beispiel_messrechner.json": "konfig/beispiel_messrechner.json",
    "konfig/beispiel_benachrichtigung.json": "konfig/beispiel_benachrichtigung.json",
    "tools/skript_benachrichtigung.py": "tools/beispiele/skript_benachrichtigung.py",
    "tools/skript_trockenlauf.py": "tools/beispiele/skript_trockenlauf.py",
    "tools/auswertung/animation_messen.py": "tools/auswertung/animation_messen.py",
    "tools/auswertung/darstellung_beispiel.py": "tools/auswertung/darstellung_beispiel.py",
    "tools/auswertung/speicher_messen.py": "tools/auswertung/speicher_messen.py",
    "tools/auswertung/zeiten_messen.py": "tools/auswertung/zeiten_messen.py",
    "tools/erkundung/README.md": "tools/erkundung/README.md",
    "tools/erkundung/daten_lesen.py": "tools/erkundung/daten_lesen.py",
    "tools/erkundung/einstellungen_lesen.py": "tools/erkundung/einstellungen_lesen.py",
    "tools/erkundung/erkundung.py": "tools/erkundung/erkundung.py",
    "tools/erkundung/psv_einstellungen_erkunden.py": (
        "tools/erkundung/psv_einstellungen_erkunden.py"
    ),
}
MESSSKRIPT_QUELLE = "docs/pruefanleitung_skript_messen.md"
MESSSKRIPT_ZIEL = "tools/skript_messen_pruefung.py"
ANLEITUNGEN = (  # Ordner anleitung/ des zusammengestellten Pakets
    "gesamttest_0.4.0.md",
    "protokoll_gesamttest_0.4.0.md",
    "installation_privat.md",
    "pruefanleitung_abgleich.md",
    "pruefanleitung_animation.md",
    "pruefanleitung_auswerten.md",
    "pruefanleitung_auswerten_vergleich.md",
    "pruefanleitung_benachrichtigung.md",
    "pruefanleitung_einstellungen_lesen.md",
    "pruefanleitung_einstellungen_schreiben.md",
    "pruefanleitung_skript.md",
    "pruefanleitung_skript_flaky.md",
)
SOFTWARE_DOCS = (
    "skript.md",
    "achsenabgleich.md",
    "pruefanleitung_skript_messen.md",
    "pruefanleitung_psv_prozesspruefung.md",
)


WEITERE_ANLEITUNGEN = {  # Quelle relativ zu in_progress/versuche -> Name im Paket
    "2026-11-02_prototyp/anleitung_test_set.md": "anleitung_test_set.md",
    "2026-11-09_pruefdateien-warteschlange/versuchsplan.md": "versuchsplan_pruefdateien.md",
}


class StickFehler(Exception):
    """Der Stick ist unvollständig oder falsch; nichts weiter tun."""


def sha256(pfad: Path) -> str:
    with pfad.open("rb") as datei:
        return hashlib.file_digest(datei, "sha256").hexdigest()


def lade_lock(software: Path) -> dict[str, dict]:
    daten = tomllib.loads((software / "uv.lock").read_text(encoding="utf-8"))
    return {p["name"]: p for p in daten["package"]}


def laufzeitpakete(lock: dict[str, dict]) -> set[str]:
    """Alle Laufzeitabhängigkeiten samt Extra ``com`` (pywin32), ohne das eigene Paket."""
    offen = [PAKET]
    gefunden: set[str] = set()
    extras = [e["name"] for e in lock[PAKET]["optional-dependencies"]["com"]]
    while offen:
        name = offen.pop()
        namen = [d["name"] for d in lock[name].get("dependencies", [])]
        for n in namen + (extras if name == PAKET else []):
            if n not in gefunden:
                gefunden.add(n)
                offen.append(n)
    return gefunden


def soll_wheels(lock: dict[str, dict]) -> dict[str, tuple[str, str, str]]:
    """Je Laufzeitpaket ``(Dateiname, sha256, Version)`` des Windows-Wheels laut ``uv.lock``."""
    ergebnis = {}
    for name in sorted(laufzeitpakete(lock)):
        eintrag = lock[name]
        wheels = [
            (w["url"].rsplit("/", 1)[1], w["hash"].removeprefix("sha256:"))
            for w in eintrag["wheels"]
        ]
        je_tag = [[w for w in wheels if w[0].endswith(f"{tag}.whl")] for tag in ZIELTAGS]
        passend = next((treffer for treffer in je_tag if treffer), [])  # wie pip: genauestes Tag
        if len(passend) != 1:
            raise StickFehler(f"{name}: {len(passend)} passende Wheels in uv.lock, erwartet 1")
        ergebnis[name] = (*passend[0], eintrag["version"])
    return ergebnis


def pruefe_wheelhouse(ordner: Path, soll: dict[str, tuple[str, str, str]], ohne: set[str]) -> None:
    """Dateiliste und Prüfsummen gegen ``uv.lock``; außerdem genau ein eigenes Wheel."""
    erwartet = {d: h for n, (d, h, _) in soll.items() if n not in ohne}
    eigene = sorted(p.name for p in ordner.glob("ldv_automation-*.whl"))
    vorhanden = {p.name for p in ordner.iterdir()} - set(eigene)
    probleme = [f"fehlt: {n}" for n in sorted(erwartet.keys() - vorhanden)]
    probleme += [f"nicht vorgesehen: {n}" for n in sorted(vorhanden - erwartet.keys())]
    probleme += [
        f"SHA-256 weicht von uv.lock ab: {n}"
        for n in sorted(vorhanden & erwartet.keys())
        if sha256(ordner / n) != erwartet[n]
    ]
    if len(eigene) != 1:
        probleme.append(f"genau ein eigenes Wheel erwartet, gefunden: {eigene}")
    if probleme:
        raise StickFehler("Wheelhouse: " + "; ".join(probleme))


def beschaffe_wheel(datei: str, soll_hash: str, paket: str, ziel: Path) -> None:
    """Aus dem Prototyp-Ordner kopieren, sonst mit pip laden; Prüfsumme immer gegen ``uv.lock``."""
    quelle = PROTOTYP_WHEELS / datei
    if quelle.is_file():
        shutil.copyfile(quelle, ziel / datei)
    else:
        print(f"{datei} liegt nicht im Repository, lade mit pip ...")
        plattform = "--platform win_amd64 --python-version 3.11 --implementation cp".split()
        subprocess.run(
            [sys.executable, "-m", "pip", "download", "--no-deps", "--only-binary=:all:"]
            + plattform
            + ["--dest", str(ziel), paket],
            check=True,
        )
    if not (ziel / datei).is_file() or sha256(ziel / datei) != soll_hash:
        (ziel / datei).unlink(missing_ok=True)
        raise StickFehler(f"{datei}: fehlt oder SHA-256 weicht von uv.lock ab")


def schreibe_summen(ordner: Path) -> int:
    """``SHA256SUMS.txt`` im Format von ``sha256sum`` (Pfade mit ``/``)."""
    dateien = sorted(p for p in ordner.rglob("*") if p.is_file() and p != ordner / SUMMEN)
    text = "".join(f"{sha256(p)}  {p.relative_to(ordner).as_posix()}\n" for p in dateien)
    (ordner / SUMMEN).write_text(text, encoding="utf-8", newline="\n")
    return len(dateien)


def pruefe_summen(ordner: Path) -> int:
    """Vergleicht alle Dateien mit ``SHA256SUMS.txt``; Fehlendes und Überzähliges ist ein Fehler."""
    liste = ordner / SUMMEN
    if not liste.is_file():
        raise StickFehler(f"{liste} fehlt (zuerst „bauen“)")
    soll = {}
    for zeile in liste.read_text(encoding="utf-8").splitlines():
        wert, _, name = zeile.partition("  ")
        soll[name] = wert
    ist = {
        p.relative_to(ordner).as_posix()
        for p in ordner.rglob("*")
        if p.is_file() and p != liste and "__pycache__" not in p.parts
    }
    probleme = [f"fehlt: {n}" for n in sorted(soll.keys() - ist)]
    probleme += [f"nicht in der Liste: {n}" for n in sorted(ist - soll.keys())]
    probleme += [
        f"verändert: {n}" for n in sorted(soll.keys() & ist) if sha256(ordner / n) != soll[n]
    ]
    if probleme:
        raise StickFehler("Prüfsummen: " + "; ".join(probleme))
    return len(soll)


def hole_messskript(software: Path) -> str:
    """Python-Block mit dem Prüfskript aus der Prüfanleitung (eine Quelle, keine zweite Fassung)."""
    text = (software / MESSSKRIPT_QUELLE).read_text(encoding="utf-8")
    teil = text.partition("## Prüfskript")[2].partition("```python\n")[2].partition("\n```")[0]
    if "def main()" not in teil:
        raise StickFehler(f"Prüfskript in {MESSSKRIPT_QUELLE} nicht gefunden")
    compile(teil, MESSSKRIPT_ZIEL, "exec")
    return teil + "\n"


def lies_build_info(wheel: Path) -> dict[str, object]:
    with zipfile.ZipFile(wheel) as archiv:
        return json.loads(archiv.read("ldv_automation/_build_info.json"))


def git(*argumente: str) -> str:
    befehl = ["git", "-C", str(REPO), *argumente]
    return subprocess.run(befehl, check=True, capture_output=True, text=True).stdout.strip()


def bauen(stick: Path, commit: str) -> None:
    git_hash = git("rev-parse", f"{commit}^{{commit}}")
    with tempfile.TemporaryDirectory(prefix="ldv_stick_") as tmp:
        klon = Path(tmp) / "repo"
        subprocess.run(
            ["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(klon)], check=True
        )
        subprocess.run(["git", "-C", str(klon), "checkout", "-q", git_hash], check=True)
        software = klon / "software"
        aus = Path(tmp) / "dist"
        subprocess.run(["uv", "build", "--wheel", "--out-dir", str(aus)], cwd=software, check=True)
        (wheel,) = aus.glob("*.whl")
        info = lies_build_info(wheel)
        projekt = tomllib.loads((software / "pyproject.toml").read_text(encoding="utf-8"))
        version = projekt["project"]["version"]
        if info.get("git_hash") != git_hash or info.get("git_dirty") is not False:
            raise StickFehler(f"Build-Info passt nicht zu {git_hash}: {info}")
        if wheel.name != f"ldv_automation-{version}-py3-none-any.whl":
            raise StickFehler(f"unerwarteter Wheel-Name {wheel.name} (Version {version})")

        soll = soll_wheels(lade_lock(software))
        wheelhouse = stick / "wheelhouse"
        wheelhouse.mkdir(parents=True, exist_ok=True)
        for alt in wheelhouse.glob("ldv_automation-*.whl"):
            alt.unlink()
        for name, (datei, wert, ver) in soll.items():
            if name != GROSS and not (wheelhouse / datei).is_file():
                beschaffe_wheel(datei, wert, f"{name}=={ver}", wheelhouse)
        shutil.copyfile(wheel, wheelhouse / wheel.name)
        pruefe_wheelhouse(wheelhouse, soll, ohne={GROSS})

        for ziel, quelle in KOPIEN.items():
            (stick / ziel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(software / quelle, stick / ziel)
        (stick / MESSSKRIPT_ZIEL).write_text(
            hole_messskript(software), encoding="utf-8", newline="\n"
        )
        (stick / "vorlagen").mkdir(exist_ok=True)
        shutil.copyfile(TEST_SET, stick / "vorlagen" / TEST_SET.name)

    kopf = "# Laufzeitpakete laut uv.lock (CPython 3.11, Windows x64); erzeugt von stick_bauen.py\n"
    pins = "".join(f"{n}=={v} --hash=sha256:{h}\n" for n, (_, h, v) in soll.items())
    (stick / "requirements_messrechner.txt").write_text(kopf + pins, "utf-8", newline="\n")
    (stick / "STAND.txt").write_text(
        f"Version: {version}\nGit-Hash: {git_hash}\ngit_dirty: false\n"
        f"Wheel: {wheel.name}\nSHA-256: {sha256(stick / 'wheelhouse' / wheel.name)}\n"
        f"Gebaut (UTC): {datetime.now(UTC).isoformat(timespec='seconds')}\n",
        "utf-8",
        newline="\n",
    )
    for cache in list(stick.rglob("__pycache__")):
        shutil.rmtree(cache)
    anzahl = schreibe_summen(stick)
    print((stick / "STAND.txt").read_text("utf-8"), end="")
    print(f"{SUMMEN}: {anzahl} Dateien. Fertig: {stick}")


def zusammenstellen(stick: Path, ziel: Path) -> None:
    ziel = ziel.resolve()
    if ziel == REPO or REPO in ziel.parents:
        raise StickFehler("Ziel muss außerhalb des Repositorys liegen (großes Wheel)")
    if ziel.exists() and any(ziel.iterdir()):
        raise StickFehler(f"Ziel ist nicht leer: {ziel}")
    pruefe_summen(stick)
    soll = soll_wheels(lade_lock(REPO / "software"))
    ohne_cache = shutil.ignore_patterns("__pycache__")
    shutil.copytree(stick, ziel, dirs_exist_ok=True, ignore=ohne_cache)
    datei, wert, ver = soll[GROSS]
    beschaffe_wheel(datei, wert, f"{GROSS}=={ver}", ziel / "wheelhouse")
    pruefe_wheelhouse(ziel / "wheelhouse", soll, ohne=set())
    (ziel / "anleitung").mkdir()
    for name in ANLEITUNGEN:
        shutil.copyfile(HIER / name, ziel / "anleitung" / name)
    for name in SOFTWARE_DOCS:
        shutil.copyfile(REPO / "software" / "docs" / name, ziel / "anleitung" / name)
    for quelle, name in WEITERE_ANLEITUNGEN.items():
        shutil.copyfile(HIER.parent / quelle, ziel / "anleitung" / name)
    schreibe_summen(ziel)
    anzahl = pruefe_summen(ziel)
    groesse = sum(p.stat().st_size for p in ziel.rglob("*") if p.is_file())
    print(f"Paket vollständig: {ziel} ({anzahl} Dateien, {groesse / 1e6:.0f} MB)")


def main(argv: list[str] | None = None) -> int:
    for strom in (sys.stdout, sys.stderr):
        strom.reconfigure(errors="replace")  # Windows-Konsole ohne UTF-8
    parser = argparse.ArgumentParser(description="Offline-Paket für den Messrechner")
    befehle = parser.add_subparsers(dest="befehl", required=True)
    p = befehle.add_parser("bauen", help="Wheel aus dem Commit bauen und stick/ füllen")
    p.add_argument("--commit", default="HEAD", help="Commit des Wheels (Standard: HEAD)")
    p.add_argument("--stick", type=Path, default=STICK, help="Ordner stick/ (für Probebauten)")
    p = befehle.add_parser("zusammenstellen", help="vollständiges Paket für den USB-Stick")
    p.add_argument("--ziel", type=Path, required=True, help="leerer Ordner außerhalb des Repos")
    p.add_argument("--stick", type=Path, default=STICK, help="Quelle (Standard: stick/)")
    p = befehle.add_parser("pruefen", help="Prüfsummen eines Pakets prüfen")
    p.add_argument("ordner", type=Path, nargs="?", default=STICK)
    a = parser.parse_args(argv)
    try:
        if a.befehl == "bauen":
            bauen(a.stick.resolve(), a.commit)
        elif a.befehl == "zusammenstellen":
            zusammenstellen(a.stick.resolve(), a.ziel)
        else:
            print(f"In Ordnung: {pruefe_summen(a.ordner)} Dateien")
    except (StickFehler, OSError, subprocess.CalledProcessError) as fehler:
        print(f"FEHLER: {fehler}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
