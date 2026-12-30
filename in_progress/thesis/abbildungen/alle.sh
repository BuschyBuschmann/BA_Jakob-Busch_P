#!/bin/bash
# Erzeugt alle Abbildungen der Thesis neu (Aufruf aus beliebigem Ordner):
#   in_progress/thesis/abbildungen/alle.sh
# Voraussetzung: software/.venv ist eingerichtet (uv sync) und die Beispieldatei liegt in Input/.
# Für einen eindeutigen Stand vorher committen: "git_dirty" in den Manifesten bezieht sich auf
# software/ und die Skripte dieses Ordners, nicht auf die erzeugten Dateien.
set -euo pipefail
hier="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python="${PYTHON:-$hier/../../../software/.venv/bin/python}"
export PYTHONDONTWRITEBYTECODE=1
for skript in ablauf messdatei oberflaeche foto schichten; do
  echo "== $skript"
  "$python" "$hier/$skript.py"
done
grep -h '"git_hash"\|"git_dirty"' "$hier"/*_manifest.json | sort | uniq -c
