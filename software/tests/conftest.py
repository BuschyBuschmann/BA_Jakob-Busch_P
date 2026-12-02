"""Gemeinsame Testeinstellungen: Die Betriebssperre (SK-2) liegt nie im Benutzerordner."""

import pytest

from ldv_automation import sperre


@pytest.fixture(autouse=True)
def _sperrdatei_temporaer(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Lenkt die Sperrdatei in ein Temp-Verzeichnis (nie die echte Sperre des Rechners)."""
    ordner = tmp_path_factory.mktemp("sperre")
    monkeypatch.setattr(sperre, "standard_pfad", lambda *a, **k: ordner / sperre.SPERRDATEI_NAME)
