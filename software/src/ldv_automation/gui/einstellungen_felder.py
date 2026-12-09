"""Widgets der Seite „Einstellungen“: Feldzeile, Anzeigefeld, Kanaltabelle (Brief UI-K1).

Reine Anzeige: Alle Entscheidungen (Zustand, Texte, Editierbarkeit) liefert das Qt-freie
:mod:`.einstellungen_modell` als :class:`~.einstellungen_modell.FeldAnzeige`. Gesperrte Eingaben
bleiben fokussierbar (Schreibschutz statt Deaktivierung), damit der Grundtext vorgelesen wird.
"""

from __future__ import annotations

import math

from PySide6.QtCore import (
    QAbstractItemModel,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
    Signal,
)
from PySide6.QtGui import QBrush, QColor, QKeyEvent, QWheelEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from ldv_automation.domaene.einstellungen import EinstellungsSpec
from ldv_automation.gui import tokens as t
from ldv_automation.gui.einstellungen_modell import (
    TEXT_KEINE_STUFEN,
    TEXT_UNGELESEN,
    TOOLTIPS_SPALTEN,
    FeldAnzeige,
    FeldZustand,
    Spalte,
    beschriftung,
    zusatztext,
)
from ldv_automation.gui.stil import setze_eigenschaft

BREITE_BESCHRIFTUNG_PX = 220
BREITE_EINGABE_MIN_PX = 160
BREITE_EINGABE_MAX_PX = 480
BREITE_EINHEIT_PX = 56
BREITE_WERT_PX = 90
FEHLER_ZUSTAENDE = frozenset({FeldZustand.FEHLER, FeldZustand.ABGELEHNT})


def _gleich(a: object, b: object) -> bool:
    if isinstance(a, int | float) and isinstance(b, int | float) and not isinstance(a, bool):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=0.0)
    return a == b


class SperrCombo(QComboBox):
    """Auswahlfeld, das im gesperrten Zustand fokussierbar, aber nicht änderbar bleibt."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.gesperrt = False

    def showPopup(self) -> None:  # noqa: N802  # Qt-Name
        """Öffnet die Liste nicht, solange das Feld gesperrt ist."""
        if not self.gesperrt:
            super().showPopup()

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802  # Qt-Name
        """Ignoriert das Mausrad (auch gesperrt: kein unbeabsichtigtes Ändern)."""
        event.ignore()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802  # Qt-Name
        """Lässt gesperrt nur Tabulator und Escape durch."""
        if self.gesperrt and event.key() not in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            event.ignore()
            return
        super().keyPressEvent(event)


class SperrCheck(QCheckBox):
    """Kontrollkästchen, das gesperrt fokussierbar, aber nicht umschaltbar ist."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.gesperrt = False

    def nextCheckState(self) -> None:  # noqa: N802  # Qt-Name
        """Schaltet nur um, wenn nicht gesperrt."""
        if not self.gesperrt:
            super().nextCheckState()


class FeldKopf(QWidget):
    """Spaltenüberschrift einer Gruppe: Feld, Eingabe, Einheit, Soll, Ist, Status."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for text, breite in (
            ("Feld", BREITE_BESCHRIFTUNG_PX),
            ("Eingabe", BREITE_EINGABE_MIN_PX),
            ("", BREITE_EINHEIT_PX),
            ("Soll", BREITE_WERT_PX),
            ("Ist", BREITE_WERT_PX),
        ):
            label = QLabel(text)
            label.setProperty("art", "gedaempft")
            label.setFixedWidth(breite)
            layout.addWidget(label)
        status = QLabel("Status")
        status.setProperty("art", "gedaempft")
        layout.addWidget(status, 1)


class FeldZeile(QWidget):
    """Eine Formularzeile: Beschriftung, Eingabe, Einheit, Soll, Ist, Status.

    Signale
    -------
    eingabe_geaendert(str, object)
        Schlüssel und neuer Wert (Text bei Textfeldern, Auswahlwert, ``bool``).
    """

    eingabe_geaendert = Signal(str, object)

    def __init__(self, schluessel: str, spec: EinstellungsSpec, parent: QWidget | None = None):
        super().__init__(parent)
        self.schluessel = schluessel
        self.spec = spec
        self._intern = False
        self._angezeigt = ""
        self.setObjectName(f"feld_{schluessel}")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        self.beschriftung = QLabel(beschriftung(spec))
        self.beschriftung.setWordWrap(True)
        self.beschriftung.setFixedWidth(BREITE_BESCHRIFTUNG_PX)
        layout.addWidget(self.beschriftung)
        self.eingabe: QLineEdit | QComboBox | QCheckBox = self._baue_eingabe()
        self.eingabe.setObjectName(f"eingabe_{schluessel}")
        self.eingabe.setMinimumWidth(BREITE_EINGABE_MIN_PX)
        self.eingabe.setMaximumWidth(BREITE_EINGABE_MAX_PX)
        layout.addWidget(self.eingabe)
        self.einheit = QLabel(spec.einheit)
        self.einheit.setProperty("art", "gedaempft")
        self.einheit.setFixedWidth(BREITE_EINHEIT_PX)
        layout.addWidget(self.einheit)
        self.soll = QLabel()
        self.ist = QLabel()
        for w, name in ((self.soll, "soll"), (self.ist, "ist")):
            w.setObjectName(f"{name}_{schluessel}")
            w.setFixedWidth(BREITE_WERT_PX)
            w.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            w.setWordWrap(True)
            layout.addWidget(w)
        self.status = QLabel()
        self.status.setObjectName(f"status_{schluessel}")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.status, 1)
        name = f"{beschriftung(spec)} ({spec.einheit})" if spec.einheit else beschriftung(spec)
        self.eingabe.setAccessibleName(name)
        self.beschriftung.setBuddy(self.eingabe)

    # --- Aufbau -------------------------------------------------------------------------------

    def _baue_eingabe(self) -> QLineEdit | QComboBox | QCheckBox:
        spec = self.spec
        if spec.schreibbarkeit != "schreibbar" or spec.typ == "float_liste":
            feld = QLineEdit()
            feld.setReadOnly(True)
            return feld
        if spec.typ == "bool":
            check = SperrCheck()
            check.toggled.connect(self._check_geaendert)
            return check
        if spec.typ == "enum" or spec.stufen_quelle is not None:
            combo = SperrCombo()
            combo.activated.connect(self._combo_gewaehlt)
            return combo
        feld = QLineEdit()
        if spec.typ in ("int", "float"):
            feld.setAlignment(Qt.AlignmentFlag.AlignRight)
        feld.editingFinished.connect(self._text_fertig)
        return feld

    # --- Eingaben -------------------------------------------------------------------------------

    def _check_geaendert(self, an: bool) -> None:
        if not self._intern:
            self.eingabe_geaendert.emit(self.schluessel, an)

    def _combo_gewaehlt(self, index: int) -> None:
        combo = self.eingabe
        if self._intern or not isinstance(combo, SperrCombo) or combo.gesperrt:
            return
        wert = combo.itemData(index)
        if wert is not None:
            self.eingabe_geaendert.emit(self.schluessel, wert)

    def _text_fertig(self) -> None:
        feld = self.eingabe
        if self._intern or not isinstance(feld, QLineEdit) or feld.isReadOnly():
            return
        # Nur echte Eingaben melden: Durchtabben darf die (mit 6 Stellen gerundete) Anzeige
        # nicht als Änderung zurückschreiben. Grenze: Eine bewusst eingetippte, textgleiche
        # Eingabe (z. B. 1234.57 bei Ist 1234.56789, rel. Abweichung ~1.7e-7) gilt in der
        # Oberfläche nicht als Änderung; das Modell selbst vergleicht mit rel. 1e-9.
        if feld.text() == self._angezeigt:
            return
        self._angezeigt = feld.text()
        self.eingabe_geaendert.emit(self.schluessel, feld.text())

    # --- Anzeige --------------------------------------------------------------------------------

    def aktualisiere(self, a: FeldAnzeige) -> None:
        """Zeigt Zustand, Texte und Eingabe gemäß ``a``."""
        self._intern = True
        try:
            self._setze_eingabe(a)
        finally:
            self._intern = False
        self.soll.setText(a.soll_text)
        self.ist.setText(a.ist_text)
        self.status.setText(a.status_text)
        fehler = a.zustand in FEHLER_ZUSTAENDE
        self.status.setProperty("art", "fehler" if fehler else "")
        setze_eigenschaft(self.status, "art", "fehler" if fehler else "")
        self.ist.setProperty("art", "gedaempft" if a.zustand is FeldZustand.UNGELESEN else "")
        setze_eigenschaft(
            self.ist, "art", "gedaempft" if a.zustand is FeldZustand.UNGELESEN else ""
        )
        self.eingabe.setAccessibleDescription(a.beschreibung)
        zusatz = zusatztext(self.spec)
        self.eingabe.setToolTip(" ".join(x for x in (a.grund or a.beschreibung, zusatz) if x))
        setze_eigenschaft(self, "zustand", a.zustand.value)

    def _setze_eingabe(self, a: FeldAnzeige) -> None:
        eingabe = self.eingabe
        sperre = not a.editierbar
        if isinstance(eingabe, QCheckBox):
            assert isinstance(eingabe, SperrCheck)
            eingabe.gesperrt = sperre
            eingabe.setChecked(a.eingabe is True)
        elif isinstance(eingabe, QComboBox):
            assert isinstance(eingabe, SperrCombo)
            eingabe.gesperrt = sperre
            self._setze_optionen(eingabe, a)
            setze_eigenschaft(eingabe, "fehler", "true" if a.zustand in FEHLER_ZUSTAENDE else "")
        else:
            eingabe.setReadOnly(sperre)
            if not eingabe.hasFocus() or sperre:
                eingabe.setText(a.eingabe_text)
                self._angezeigt = eingabe.text()
            eingabe.setPlaceholderText(a.leer_text if not a.eingabe_text else "")
            setze_eigenschaft(eingabe, "fehler", "true" if a.zustand in FEHLER_ZUSTAENDE else "")
            setze_eigenschaft(eingabe, "fest", "true" if a.aenderung_markiert else "false")

    @staticmethod
    def _setze_optionen(combo: SperrCombo, a: FeldAnzeige) -> None:
        optionen = a.optionen or ()
        vorhanden = [(combo.itemText(i), combo.itemData(i)) for i in range(combo.count())]
        if list(optionen) != vorhanden:
            combo.clear()
            if not optionen:
                combo.addItem(TEXT_KEINE_STUFEN, None)
            for text, wert in optionen:
                combo.addItem(text, wert)
        index = -1
        for i, (_text, wert) in enumerate(optionen):
            if a.eingabe is not None and _gleich(wert, a.eingabe):
                index = i
        combo.setCurrentIndex(index)
        if index < 0 and optionen:
            combo.setPlaceholderText(a.leer_text)


class AnzeigeFeld(FeldZeile):
    """Nur lesbares Feld mit Schloss und Grundtext (UI-10); fokussierbar, nicht änderbar."""

    def __init__(self, schluessel: str, spec: EinstellungsSpec, parent: QWidget | None = None):
        super().__init__(schluessel, spec, parent)
        self.setObjectName(f"anzeige_{schluessel}")

    def _baue_eingabe(self) -> QLineEdit:
        feld = QLineEdit()
        feld.setReadOnly(True)
        feld.setAlignment(Qt.AlignmentFlag.AlignRight)
        return feld

    def aktualisiere(self, a: FeldAnzeige) -> None:
        """Zeigt den Ist-Wert (oder „Noch nicht gelesen“) schreibgeschützt."""
        super().aktualisiere(a)
        eingabe = self.eingabe
        assert isinstance(eingabe, QLineEdit)
        eingabe.setText(a.ist_text if a.ist_text != TEXT_UNGELESEN else "")
        eingabe.setPlaceholderText(a.leer_text if a.ist_text == TEXT_UNGELESEN else "")


# --- Kanaltabelle ----------------------------------------------------------------------

ROLLE_SCHLUESSEL = Qt.ItemDataRole.UserRole
ROLLE_OPTIONEN = Qt.ItemDataRole.UserRole + 1
ROLLE_ANGEZEIGT = Qt.ItemDataRole.UserRole + 2
STATUS_TITEL = "Status"


class _AuswahlDelegate(QStyledItemDelegate):
    """Auswahl-Editor für Enum- und Stufenzellen (Werte aus dem Zellmodell)."""

    def createEditor(  # noqa: N802  # Qt-Name
        self,
        parent: QWidget,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> QWidget:
        """Erzeugt die Auswahl aus den Optionen der Zelle."""
        optionen = index.data(ROLLE_OPTIONEN)
        if not optionen:
            return super().createEditor(parent, option, index)
        combo = QComboBox(parent)
        for text, _wert in optionen:
            combo.addItem(text)
        return combo

    def setEditorData(self, editor: QWidget, index: QModelIndex | QPersistentModelIndex) -> None:  # noqa: N802
        """Wählt den aktuellen Zelltext."""
        if isinstance(editor, QComboBox):
            editor.setCurrentText(str(index.data(Qt.ItemDataRole.EditRole)))
        else:
            super().setEditorData(editor, index)

    def setModelData(  # noqa: N802
        self, editor: QWidget, model: QAbstractItemModel, index: QModelIndex | QPersistentModelIndex
    ) -> None:
        """Schreibt die Auswahl als Text in die Zelle."""
        if isinstance(editor, QComboBox):
            model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)
        else:
            super().setModelData(editor, model, index)


class KanalTabelle(QTableWidget):
    """Tabelle „eine Zeile je Kanal“ (Kanäle, Filter, Fenster, SE).

    Die Kanalbeschriftung steht im senkrechten Kopf und bleibt beim horizontalen Scrollen
    sichtbar. Pfeiltasten wechseln Zellen, Enter/F2 bearbeitet, Esc verwirft, Tab bleibt in
    der Tabelle bis zur letzten Zelle.

    Signale
    -------
    eingabe_geaendert(str, object)
        Schlüssel und neuer Wert (``bool`` oder Text).
    """

    eingabe_geaendert = Signal(str, object)

    def __init__(
        self, reiter: str, spalten: tuple[Spalte, ...], parent: QObject | None = None
    ) -> None:
        super().__init__(parent if isinstance(parent, QWidget) else None)
        self.reiter = reiter
        self.spalten = spalten
        self.setObjectName(f"tabelle_{reiter}")
        self.setAccessibleName(f"Kanaltabelle {reiter}")
        self._intern = False
        self._kanaele = 0
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self.setTabKeyNavigation(True)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setItemDelegate(_AuswahlDelegate(self))
        self.verticalHeader().setDefaultSectionSize(t.ZEILENHOEHE_TABELLE_PX)
        self.setColumnCount(len(spalten) + 1)
        titel = [s.titel for s in spalten] + [STATUS_TITEL]
        self.setHorizontalHeaderLabels(titel)
        for i, s in enumerate(spalten):
            self.setColumnWidth(i, s.breite_px)
            kopf = self.horizontalHeaderItem(i)
            if kopf is not None and s.titel in TOOLTIPS_SPALTEN:
                kopf.setToolTip(TOOLTIPS_SPALTEN[s.titel])
        self.setColumnWidth(len(spalten), 260)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._passe_hoehe()
        self.itemChanged.connect(self._zelle_geaendert)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802  # Qt-Name
        """Enter bearbeitet die aktuelle Zelle (wie F2)."""
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self.state() is QAbstractItemView.State.NoState
        ):
            index = self.currentIndex()
            if index.isValid() and self.edit(index):
                return
        super().keyPressEvent(event)

    def _zelle_geaendert(self, item: QTableWidgetItem) -> None:
        if self._intern:
            return
        schluessel = item.data(ROLLE_SCHLUESSEL)
        if not schluessel:
            return
        if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            wert: bool | str = item.checkState() is Qt.CheckState.Checked
        else:
            wert = item.text()
        # Nur echte Eingaben melden (nicht die gerundete Anzeige beim Durchtabben); eine
        # textgleiche bewusste Eingabe (1234.57 bei Ist 1234.56789) gilt nicht als Änderung.
        if wert == item.data(ROLLE_ANGEZEIGT):
            return
        self._intern = True
        try:
            item.setData(ROLLE_ANGEZEIGT, wert)
        finally:
            self._intern = False
        self.eingabe_geaendert.emit(schluessel, wert)

    def setze_kanaele(self, anzahl: int) -> None:
        """Legt ``anzahl`` Zeilen an (Kanalnamen setzt :meth:`setze_zeile`)."""
        self._intern = True
        try:
            self.setRowCount(anzahl)
            self._kanaele = anzahl
        finally:
            self._intern = False
        self._passe_hoehe()

    def _passe_hoehe(self) -> None:
        """Höhe nach Zeilenzahl: keine verschachtelte senkrechte Bildlaufleiste."""
        zeilen = max(self.rowCount(), 1)
        hoehe = (
            self.horizontalHeader().sizeHint().height()
            + zeilen * t.ZEILENHOEHE_TABELLE_PX
            + self.horizontalScrollBar().sizeHint().height()
            + 2 * self.frameWidth()
        )
        self.setFixedHeight(hoehe)
        self.updateGeometry()

    def setze_zeile(
        self, zeile: int, kopf: str, anzeigen: list[FeldAnzeige], status: str, schluessel: list[str]
    ) -> None:
        """Zeigt die Felder einer Kanalzeile (Spalten in der Reihenfolge von ``spalten``)."""
        self._intern = True
        try:
            self.setVerticalHeaderItem(zeile, QTableWidgetItem(kopf))
            for spalte, (a, key) in enumerate(zip(anzeigen, schluessel, strict=True)):
                self._setze_zelle(zeile, spalte, a, key)
            item = self.item(zeile, len(self.spalten))
            if item is None:
                item = QTableWidgetItem()
                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
                self.setItem(zeile, len(self.spalten), item)
            item.setText(status)
            item.setToolTip(status)
        finally:
            self._intern = False

    def _setze_zelle(self, zeile: int, spalte: int, a: FeldAnzeige, key: str) -> None:
        item = self.item(zeile, spalte)
        if item is None:
            item = QTableWidgetItem()
            self.setItem(zeile, spalte, item)
        name = f"{self.verticalHeaderItem(zeile).text()}, {self.spalten[spalte].titel}"
        item.setData(ROLLE_SCHLUESSEL, key)
        item.setData(ROLLE_OPTIONEN, a.optionen if a.editierbar else None)
        flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        ist_bool = self.spalten[spalte].feld in _BOOL_FELDER
        if ist_bool:
            if a.editierbar:
                flags |= Qt.ItemFlag.ItemIsUserCheckable
            item.setCheckState(
                Qt.CheckState.Checked if a.eingabe is True else Qt.CheckState.Unchecked
            )
            item.setText("")
        else:
            if a.editierbar:
                flags |= Qt.ItemFlag.ItemIsEditable
            item.setText(
                a.eingabe_text
                if a.eingabe_text
                else (
                    a.ist_text
                    if a.zustand is FeldZustand.ANZEIGE and a.ist_text != TEXT_UNGELESEN
                    else ""
                )
            )
            item.setData(Qt.ItemDataRole.CheckStateRole, None)
        item.setData(
            ROLLE_ANGEZEIGT,
            item.checkState() is Qt.CheckState.Checked if ist_bool else item.text(),
        )
        item.setFlags(flags)
        item.setToolTip(a.status_text)
        item.setData(Qt.ItemDataRole.AccessibleTextRole, f"{name}: {item.text() or ''}")
        item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, a.beschreibung)
        farbe = (
            t.C_FEHLER_BG
            if a.zustand in FEHLER_ZUSTAENDE
            else t.C_AKTIV_BG
            if a.zustand is FeldZustand.GEAENDERT
            else t.C_DEAKTIVIERT_BG
            if not a.editierbar
            else t.C_FLAECHE
        )
        item.setBackground(QBrush(QColor(farbe)))
        item.setForeground(
            QBrush(QColor(t.C_FEHLER if a.zustand in FEHLER_ZUSTAENDE else t.C_TEXT))
        )


_BOOL_FELDER = frozenset(
    {"aktiv", "referenz", "iepe", "differenzeingang", "invertiert", "se_aktiv"}
)
"""Spaltenfelder vom Typ bool (Kontrollkästchen in der Zelle)."""
