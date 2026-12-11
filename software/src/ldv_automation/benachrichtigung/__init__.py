"""Benachrichtigung des Nutzers (R-025): E-Mail über Outlook, weitere Kanäle später.

Nur Standardbibliothek; das Paket importiert nichts aus ``ablauf``, ``sitzung`` oder ``gui``.
Ausnahme: ``outlook.py`` importiert pywin32 (innerhalb der Methode). Die Ablaufsteuerung meldet
Anlässe, die Sitzung leitet sie an den :class:`Benachrichtiger` weiter (Plan A6, ADR-040).
"""

from ldv_automation.benachrichtigung.adressbuch import (
    Adressbuch,
    AdressbuchFehler,
    lade_adressbuch,
    pruefe_adressbuch,
    speichere_standard,
)
from ldv_automation.benachrichtigung.benachrichtiger import (
    FRIST_STANDARD_S,
    Benachrichtiger,
    Zeitquelle,
)
from ldv_automation.benachrichtigung.kanal import (
    AttrappenModus,
    Kanal,
    MailAttrappe,
    ZustellFehler,
)
from ldv_automation.benachrichtigung.modell import (
    Anlass,
    Empfaenger,
    Nachricht,
    ZustellStatus,
    Zustellung,
)

__all__ = [
    "FRIST_STANDARD_S",
    "Adressbuch",
    "AdressbuchFehler",
    "Anlass",
    "AttrappenModus",
    "Benachrichtiger",
    "Empfaenger",
    "Kanal",
    "MailAttrappe",
    "Nachricht",
    "Zeitquelle",
    "ZustellFehler",
    "ZustellStatus",
    "Zustellung",
    "lade_adressbuch",
    "pruefe_adressbuch",
    "speichere_standard",
]
