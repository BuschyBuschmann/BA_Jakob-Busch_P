"""Gemeinsames der Abbildungsskripte: Ablage neben dem Skript, Herkunft, Manifest.

Der Git-Hash steht im Manifest (``<name>_manifest.json``) und in den PDF-Metadaten, nicht im Bild
und nicht in der Bildunterschrift. PDF-Dateien tragen kein Erstellungsdatum und sind damit bei
gleichem Stand reproduzierbar.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[2]


def relativ(pfad: Path) -> str:
    """Pfad relativ zum Repo (außerhalb des Repos nur der Dateiname)."""
    pfad = pfad.resolve()
    return pfad.relative_to(REPO).as_posix() if pfad.is_relative_to(REPO) else pfad.name


def sha256(pfad: Path) -> str:
    """SHA-256 einer Datei."""
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def git_stand() -> tuple[str, bool | None]:
    """Git-Hash und ob ``software/`` oder ein Abbildungsskript uncommittete Änderungen hat."""

    def git(*befehl: str) -> str:
        return subprocess.run(
            ["git", "-C", str(REPO), *befehl], capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        skripte = [relativ(p) for p in (*HIER.glob("*.py"), HIER / "alle.sh")]
        return git("rev-parse", "HEAD"), bool(
            git("status", "--porcelain", "--", "software", *skripte)
        )
    except (OSError, subprocess.CalledProcessError):
        return "unbekannt", None


def speichere_pdf(
    figur: Any, name: str, quelle: Path | None = None, *, zuschneiden: bool = False
) -> Path:
    """Speichert die Figur als ``<name>.pdf`` neben den Skripten (ohne Erstellungsdatum).

    ``zuschneiden`` schneidet leere Ränder ab (ausgeblendete Fußzeile der Kohärenzkarte).
    """
    ziel = HIER / f"{name}.pdf"
    stand, dirty = git_stand()
    herkunft = f"Git-Hash {stand}; uncommittete Aenderungen: {dirty}"
    if quelle is not None:
        herkunft = f"Quelle {quelle.name}, SHA-256 {sha256(quelle)}; {herkunft}"
    optionen: dict[str, Any] = {"bbox_inches": "tight", "pad_inches": 0.03} if zuschneiden else {}
    figur.savefig(
        ziel, metadata={"Title": name, "Subject": herkunft, "CreationDate": None}, **optionen
    )
    return ziel


def schreibe_manifest(
    name: str,
    skript: Path,
    dateien: Sequence[Path],
    zahlen: dict[str, Any],
    quellen: Sequence[Path] = (),
) -> Path:
    """Schreibt ``<name>_manifest.json``: Skript, Stand, Quellen mit SHA-256, Zahlen."""
    from importlib.metadata import PackageNotFoundError, version

    try:
        paket = version("ldv-automation")
    except PackageNotFoundError:
        paket = "unbekannt"
    stand, dirty = git_stand()
    ziel = HIER / f"{name}_manifest.json"
    ziel.write_text(
        json.dumps(
            {
                "skript": relativ(skript),
                "erzeugt_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "git_hash": stand,
                "git_dirty": dirty,
                "paket_version": paket,
                "quellen": [{"datei": relativ(q), "sha256": sha256(q)} for q in quellen],
                "dateien": [d.name for d in dateien],
                "zahlen": zahlen,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return ziel
