"""Outlook-Kanal (R-025): übergibt die Nachricht über die COM-Schnittstelle an Outlook.

Dies ist neben ``geraet/com/pywin32_bindung.py`` die einzige Datei mit pywin32-Import (Importtest).
Die Importe stehen in der Methode, damit das Modul unter Linux importierbar bleibt.

Voraussetzungen am Messrechner (am Gerät **unbestätigt**, Gerätetest C8): klassisches Outlook
für Windows mit eingerichtetem Mail-Konto des Messrechners; das „neue Outlook“ hat keine
COM-Schnittstelle. ``Send()`` legt die Nachricht in den Postausgang bzw. sendet sie; ob sie den
Empfänger erreicht, weiß die Software nicht („an Outlook übergeben“, nicht „zugestellt“).

Abdeckung: Die Logik ist mit einem Ersatzmodul für ``win32com``/``pythoncom`` unter Linux
getestet; die echte COM-Schnittstelle ist nur am Messrechner prüfbar.
"""

from __future__ import annotations

from ldv_automation.benachrichtigung.kanal import ZustellFehler
from ldv_automation.benachrichtigung.modell import Empfaenger, Nachricht, bereinige_ausnahmetext

PROGID = "Outlook.Application"
"""ProgID der Outlook-Automation."""

_MAIL_ITEM = 0
"""``olMailItem`` für ``CreateItem``."""


class OutlookKanal:
    """Kanal ``outlook``: ``Dispatch("Outlook.Application")``, ``CreateItem(0)``, ``Send()``.

    Der Aufruf initialisiert COM im aufrufenden Thread (``CoInitialize``) und gibt es am Ende
    wieder frei; der :class:`~.benachrichtiger.Benachrichtiger` ruft ihn nie im Geräte-Thread
    auf (dort läuft die PSV-COM-Verbindung, ADR-008).
    """

    name = "outlook"

    def sende(self, nachricht: Nachricht, empfaenger: Empfaenger) -> None:
        """Erzeugt eine Mail und sendet sie.

        Raises
        ------
        ZustellFehler
            Ohne Outlook-Adresse des Empfängers, ohne pywin32 oder bei jedem Fehler von Outlook
            (Text bereinigt: ohne Adresse, URL, Token).
        """
        adresse = empfaenger.kennungen.get(self.name)
        if not adresse:
            raise ZustellFehler("keine Outlook-Adresse für diesen Empfänger im Adressbuch")
        try:
            import pythoncom
            import win32com.client
        except ImportError:
            raise ZustellFehler("pywin32 nicht verfügbar (nur unter Windows)") from None
        pythoncom.CoInitialize()
        try:
            # Late Binding wie im COM-Adapter (ADR-003): nie gen_py.
            app = win32com.client.dynamic.Dispatch(PROGID)
            mail = app.CreateItem(_MAIL_ITEM)
            mail.To = adresse
            mail.Subject = nachricht.betreff
            mail.Body = nachricht.text
            mail.Send()
        except Exception as fehler:  # COM-Fehler (com_error u. a.) in definierten Fehler wandeln
            text = bereinige_ausnahmetext(str(fehler), (adresse,))
            raise ZustellFehler(f"Outlook: {type(fehler).__name__}: {text}") from None
        finally:
            app = None
            mail = None  # COM-Objekte vor CoUninitialize freigeben
            pythoncom.CoUninitialize()
