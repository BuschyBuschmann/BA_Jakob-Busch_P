"""Gruppe „Lokales KS“ der Auswahlspalte (R-070, Design-Brief B2): nur das Widget.

Zwei Kontrollkästchen und eine Statuszeile; Zustand, Texte und Berechnung stehen Qt-frei in
:mod:`.ks_zustand`, die Verdrahtung im Reiter. Das Widget meldet nur die Bedienung des Nutzers
(Signal :attr:`~KsGruppe.geaendert`); ``setze`` ändert die Anzeige ohne Signal. Dünnes Widgetmodul
(Abdeckung nur mit ``pytest -m gui``).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QCheckBox, QLabel, QSizePolicy, QVBoxLayout, QWidget

from ldv_automation.gui import tokens as t
from ldv_automation.gui.anzeige import Hinweis
from ldv_automation.gui.hinweisband import Hinweisband
from ldv_automation.gui.ks_zustand import (
    TEXT_GRUND_UMKEHREN,
    TEXT_GRUPPE,
    TEXT_KS_AN,
    TEXT_UMKEHREN,
)
from ldv_automation.gui.stil import schrift

__all__ = ["KsBand", "KsGruppe"]

_QWIDGETSIZE_MAX = 16777215  # Qt: QWIDGETSIZE_MAX (keine Höhenbegrenzung)


class KsBand(Hinweisband):
    """Hinweisband des lokalen KS (Zone AE, genau ein Band): ranghöchster Hinweis, Rest im Tooltip.

    Wie das Band der Ansicht 6 mit Mindesthöhe statt fester Höhe, damit lange Texte umbrechen.
    Der Tooltip und die Beschreibung für Hilfstechnik tragen alle Hinweise (Rang 1 zuerst).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("band_ks")
        self.setAccessibleName("Hinweis zum lokalen KS")
        self.text.setWordWrap(True)
        self.setMinimumHeight(t.HOEHE_HINWEISBAND_PX)
        self.setMaximumHeight(_QWIDGETSIZE_MAX)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

    def zeige_alle(self, hinweis: Hinweis | None, alle: str) -> bool:
        """Zeigt ``hinweis``; ``alle`` (alle Hinweise zeilenweise) steht im Tooltip."""
        geaendert = self.zeige(hinweis)
        self.text.setToolTip(alle)
        self.setAccessibleDescription(alle)
        self._hoehe_anpassen()
        return geaendert

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802  # Qt-Name
        """Passt die Mindesthöhe an den umbrochenen Text an."""
        super().resizeEvent(event)
        self._hoehe_anpassen()

    def _hoehe_anpassen(self) -> None:
        breite = self.text.width()
        noetig = max(t.HOEHE_HINWEISBAND_PX, self.text.heightForWidth(breite) + 12)
        if noetig != self.minimumHeight():
            self.setMinimumHeight(noetig)
            self.updateGeometry()


class KsGruppe(QWidget):
    """Kästchen „Lokales KS verwenden“ und „Normale umkehren“ samt Statuszeile.

    Signals
    -------
    geaendert
        Der Nutzer hat eines der Kästchen umgeschaltet (nicht bei :meth:`setze`).
    """

    geaendert = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ks_gruppe")
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 8, 0)
        v.setSpacing(4)
        titel = QLabel(TEXT_GRUPPE)
        titel.setObjectName("lbl_ks_titel")
        titel.setFont(schrift(fett=True))
        v.addWidget(titel)
        self.chk_an = QCheckBox(TEXT_KS_AN)
        self.chk_an.setObjectName("chk_ks_an")
        self.chk_an.setAccessibleName(TEXT_KS_AN)
        self.chk_umkehren = QCheckBox(TEXT_UMKEHREN)
        self.chk_umkehren.setObjectName("chk_ks_umkehren")
        self.chk_umkehren.setAccessibleName(TEXT_UMKEHREN)
        for kasten in (self.chk_an, self.chk_umkehren):
            kasten.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            kasten.toggled.connect(self._umgeschaltet)
            v.addWidget(kasten)
        self.lbl_status = QLabel()
        self.lbl_status.setObjectName("lbl_ks_status")
        self.lbl_status.setAccessibleName("Status lokales KS")
        self.lbl_status.setProperty("art", "gedaempft")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(self.lbl_status)
        self.setze(an=False, umkehren=False, grund=None, status="")

    def _umgeschaltet(self, _an: bool) -> None:
        self.geaendert.emit()

    def an(self) -> bool:
        """Stand von „Lokales KS verwenden“."""
        return self.chk_an.isChecked()

    def umkehren(self) -> bool:
        """Stand von „Normale umkehren“."""
        return self.chk_umkehren.isChecked()

    def tab_kette(self) -> list[QWidget]:
        """Fokusreihenfolge der Gruppe: „Lokales KS verwenden“, „Normale umkehren“."""
        return [self.chk_an, self.chk_umkehren]

    def setze(self, *, an: bool, umkehren: bool, grund: str | None, status: str) -> None:
        """Zeigt Zustand, Sperre und Statuszeile (ohne Signal).

        Parameters
        ----------
        an, umkehren : bool
            Stand der Kästchen.
        grund : str or None
            Sperrgrund: beide Kästchen gesperrt, Tooltip = Grund (``None`` = bedienbar).
        status : str
            Text der Statuszeile.
        """
        for kasten, wert in ((self.chk_an, an), (self.chk_umkehren, umkehren)):
            kasten.blockSignals(True)
            kasten.setChecked(wert)
            kasten.blockSignals(False)
        gesperrt = grund is not None
        self.chk_an.setEnabled(not gesperrt)
        self.chk_an.setToolTip(grund or "")
        self.chk_umkehren.setEnabled(not gesperrt and an)
        self.chk_umkehren.setToolTip(grund or ("" if an else TEXT_GRUND_UMKEHREN))
        self.lbl_status.setText(status)
        self.lbl_status.setToolTip(status)
        self.lbl_status.setAccessibleDescription(status)
        self.updateGeometry()
