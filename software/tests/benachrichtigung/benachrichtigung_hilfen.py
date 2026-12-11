"""Hilfen der Benachrichtigungstests: synthetisches Adressbuch (nur example.invalid)."""

from __future__ import annotations

from ldv_automation.benachrichtigung import Adressbuch, pruefe_adressbuch

ADRESSE_DANIEL = "daniel.beispiel@example.invalid"
ADRESSE_FLORIAN = "florian.beispiel@example.invalid"
ADRESSE_ANNA = "anna.beispiel@example.invalid"


def buch(*kanaele: str) -> Adressbuch:
    """Adressbuch mit Daniel, Florian (Standard) und Anna; Adressen je Kanal in ``kanaele``."""
    namen = kanaele or ("outlook",)

    def eintrag(adresse: str) -> dict[str, str]:
        return dict.fromkeys(namen, adresse)

    return pruefe_adressbuch(
        {
            "art": "ldv-benachrichtigung",
            "schema_version": 1,
            "adressbuch": {
                "Daniel": eintrag(ADRESSE_DANIEL),
                "Florian": eintrag(ADRESSE_FLORIAN),
                "Anna": eintrag(ADRESSE_ANNA),
            },
            "standard": ["Daniel", "Florian"],
        },
        sha256="ab" * 32,
    )
