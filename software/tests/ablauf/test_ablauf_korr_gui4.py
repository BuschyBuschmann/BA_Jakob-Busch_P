"""KORR-GUI-4 MINOR B: ``EinstellungsLesung.gesperrt`` mit echter Lesung (Kern der Dialogsperre).

KORR-GUI-2 Befund 2: Eine Lesung, in der PSV einzelne Felder als gesperrt meldet, gilt auch bei
``ok=True`` nicht als erfolgreiches Zurücklesen. Der GUI-Test nutzt nur eine Attrappe; hier wird die
echte Eigenschaft geprüft.
"""

from __future__ import annotations

from datetime import UTC, datetime

from ldv_automation.ablauf.einstellungen import EinstellungsLesung
from ldv_automation.geraet.schnittstelle import TEXT_EINSTELLUNGEN_GESPERRT

ZEIT = datetime(2026, 12, 25, tzinfo=UTC)
FELD = "kanal.1.eingangsbereich_v"


def _lesung(**kw: object) -> EinstellungsLesung:
    args: dict[str, object] = {"anfrage": 1, "ok": True, "meldung": None, "zeit": ZEIT}
    args.update(kw)
    return EinstellungsLesung(**args)  # type: ignore[arg-type]


def test_gesperrtes_einzelfeld_macht_die_lesung_gesperrt_trotz_ok() -> None:
    lesung = _lesung(nicht_lesbar={FELD: f"{TEXT_EINSTELLUNGEN_GESPERRT} (Dialog offen)."})
    assert lesung.ok and lesung.meldung is None
    assert lesung.gesperrt is True


def test_gesperrtes_feld_unter_mehreren_nicht_lesbaren_genuegt() -> None:
    lesung = _lesung(
        nicht_lesbar={
            "kanal.1.name": "Der Kanal unterstützt keinen Namen.",
            FELD: TEXT_EINSTELLUNGEN_GESPERRT.upper(),  # Groß-/Kleinschreibung egal
        }
    )
    assert lesung.gesperrt is True


def test_nicht_lesbare_felder_ohne_sperrtext_sind_nicht_gesperrt() -> None:
    lesung = _lesung(nicht_lesbar={FELD: "Der Kanal unterstützt keinen Eingangsbereich."})
    assert lesung.gesperrt is False
    assert _lesung().gesperrt is False


def test_sperrtext_in_der_meldung_macht_die_lesung_gesperrt() -> None:
    lesung = _lesung(ok=False, meldung=f"PSV: {TEXT_EINSTELLUNGEN_GESPERRT}.")
    assert lesung.gesperrt is True
