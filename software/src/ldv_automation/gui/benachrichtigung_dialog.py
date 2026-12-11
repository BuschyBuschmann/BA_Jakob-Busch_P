"""Dialog „Benachrichtigung“ (Brief A6-2, ADR-040): Empfänger, Kanäle, Test, letzte Zustellungen.

Nicht modal; die Wahl wirkt sofort auf die Sitzung. Der Dialog zeigt nur Namen, nie Adressen, und
blockiert nichts: Die Testnachricht wird eingereiht (``warte=False``) und das Ergebnis über das
Benachrichtigungsbild der Sitzung abgeholt (keine eigene Abfrage-Schleife, kein Thread). Alle
Aufrufe laufen im GUI-Thread.
"""

from __future__ import annotations

import itertools

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ldv_automation.gui import tokens as t
from ldv_automation.gui.anzeige import (
    BEN_AUS,
    BEN_EMPFAENGER_HINWEIS,
    BEN_ERKLAERUNG,
    BEN_KEIN_ADRESSBUCH,
    BEN_KEIN_EMPFAENGER,
    BEN_TEST_LAEUFT,
    BEN_TITEL,
    BEN_UEBERGEBEN_HINWEIS,
    kanal_zeile,
    letzte_zustellungen,
    namen_text,
    ohne_adresse,
    standard_abweicht,
    testnachricht_ergebnis_text,
    zustell_zeile,
)
from ldv_automation.gui.fassade import BenachrichtigungsKern
from ldv_automation.gui.stil import schrift
from ldv_automation.sitzung import Anlass, BenachrichtigungsBild, Zustellung

MIN_GROESSE = QSize(560, 440)
"""Mindestgröße des Dialogs (Brief: ca. 560 x 440; darüber hinaus scrollt der Inhalt)."""
TABELLE_MIN_HOEHE_PX = 190
SPALTEN = ("Zeit", "Kanal", "Empfänger", "Anlass", "Ergebnis")
STANDARD_PRAEFIX = "Standard nicht gespeichert: "


def _hinweis(text: str, *, klein: bool = False) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setProperty("art", "gedaempft")
    if klein:
        label.setFont(schrift(t.SCHRIFT_PT_PROTOKOLL))
    return label


class BenachrichtigungDialog(QDialog):
    """Dialog „Benachrichtigung“.

    Parameters
    ----------
    kern : BenachrichtigungsKern
        Befehle und Bild der Benachrichtigung (die Sitzung).
    bild : BenachrichtigungsBild or None
        Anfangsstand; ``None`` zeigt „…“ (Laden) mit allem deaktiviert.
    parent : QWidget, optional
        Elternfenster (für den Aufruf aus dem Startdialog: der Startdialog, damit der nicht
        modale Dialog bedienbar bleibt).
    rueckfokus : QWidget, optional
        Widget, das beim Schließen den Fokus erhält (Chip bzw. „ändern …“).

    Signale
    -------
    geaendert()
        Wahl, Test oder Speichern haben den Zustand der Sitzung verändert.
    standard_gespeichert()
        „Als Standard speichern“ war erfolgreich.
    standard_nicht_gespeichert(str)
        „Als Standard speichern“ scheiterte; Grund ohne Adresse.
    """

    geaendert = Signal()
    standard_gespeichert = Signal()
    standard_nicht_gespeichert = Signal(str)

    def __init__(
        self,
        kern: BenachrichtigungsKern,
        bild: BenachrichtigungsBild | None,
        parent: QWidget | None = None,
        *,
        rueckfokus: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("dialog_benachrichtigung")
        self.setWindowTitle(BEN_TITEL)
        self.setModal(False)
        self.setMinimumSize(MIN_GROESSE)
        self.resize(640, 600)
        self._kern = kern
        self._bild: BenachrichtigungsBild | None = None
        self._rueckfokus = rueckfokus
        self._test_laeuft = False
        self._test_nummer_vorher = 0
        self._namen: tuple[str, ...] = ()
        self._kanal_namen: tuple[str, ...] = ()
        self._kaesten: list[QCheckBox] = []
        self._kanal_labels: list[QLabel] = []

        aussen = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setObjectName("ben_scroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        inhalt = QWidget()
        inhalt.setObjectName("ben_inhalt")
        self._spalte = QVBoxLayout(inhalt)
        scroll.setWidget(inhalt)
        self.bereich = scroll
        aussen.addWidget(scroll, 1)

        titel = QLabel(BEN_TITEL)
        titel.setFont(schrift(t.SCHRIFT_PT_TITEL, fett=True))
        self._spalte.addWidget(titel)
        erklaerung = QLabel(BEN_ERKLAERUNG)
        erklaerung.setWordWrap(True)
        self._spalte.addWidget(erklaerung)
        self.lbl_status = QLabel()
        self.lbl_status.setObjectName("ben_status")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setProperty("art", "fehler")
        self._spalte.addWidget(self.lbl_status)

        self._ueberschrift("Empfänger")
        self._kasten_spalte = QVBoxLayout()
        self._spalte.addLayout(self._kasten_spalte)
        zeile = QHBoxLayout()
        self.btn_standard = QPushButton("Standard")
        self.btn_standard.setObjectName("btn_ben_standard")
        self.btn_keine = QPushButton("Keine")
        self.btn_keine.setObjectName("btn_ben_keine")
        self.btn_speichern = QPushButton("Als Standard speichern")
        self.btn_speichern.setObjectName("btn_ben_speichern")
        for knopf in (self.btn_standard, self.btn_keine, self.btn_speichern):
            knopf.setAutoDefault(False)
            knopf.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            zeile.addWidget(knopf)
        zeile.addStretch(1)
        self._spalte.addLayout(zeile)
        self._spalte.addWidget(_hinweis(BEN_EMPFAENGER_HINWEIS))
        self.lbl_speichern = QLabel()
        self.lbl_speichern.setObjectName("ben_speichern_meldung")
        self.lbl_speichern.setWordWrap(True)
        self._spalte.addWidget(self.lbl_speichern)

        self._ueberschrift("Kanäle")
        self._kanal_spalte = QVBoxLayout()
        self._spalte.addLayout(self._kanal_spalte)
        self._spalte.addWidget(_hinweis(BEN_UEBERGEBEN_HINWEIS, klein=True))

        self.btn_test = QPushButton("Testnachricht senden")
        self.btn_test.setObjectName("btn_ben_test")
        self.btn_test.setAutoDefault(False)
        self.btn_test.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        test_zeile = QHBoxLayout()
        test_zeile.addWidget(self.btn_test)
        test_zeile.addStretch(1)
        self._spalte.addLayout(test_zeile)
        self.lbl_ergebnis = QLabel()
        self.lbl_ergebnis.setObjectName("ben_ergebnis")
        self.lbl_ergebnis.setWordWrap(True)
        self._spalte.addWidget(self.lbl_ergebnis)

        self._ueberschrift("Letzte Zustellungen")
        tabelle = QTableWidget(0, len(SPALTEN))
        tabelle.setObjectName("tabelle_zustellungen")
        tabelle.setHorizontalHeaderLabels(list(SPALTEN))
        tabelle.verticalHeader().setVisible(False)
        tabelle.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        tabelle.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        tabelle.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        tabelle.setTextElideMode(Qt.TextElideMode.ElideNone)
        tabelle.setMinimumHeight(TABELLE_MIN_HOEHE_PX)
        tabelle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        tabelle.setAccessibleName("Letzte Zustellungen")
        kopf = tabelle.horizontalHeader()
        for nr in range(len(SPALTEN) - 1):
            kopf.setSectionResizeMode(nr, QHeaderView.ResizeMode.ResizeToContents)
        kopf.setStretchLastSection(True)
        self.tabelle = tabelle
        self._spalte.addWidget(tabelle, 1)

        self.btn_schliessen = QPushButton("Schließen")
        self.btn_schliessen.setObjectName("btn_ben_schliessen")
        self.btn_schliessen.setAutoDefault(False)
        self.btn_schliessen.setDefault(False)
        schliessen_zeile = QHBoxLayout()
        schliessen_zeile.addStretch(1)
        schliessen_zeile.addWidget(self.btn_schliessen)
        aussen.addLayout(schliessen_zeile)

        self.btn_standard.clicked.connect(self._waehle_standard)
        self.btn_keine.clicked.connect(self._waehle_keine)
        self.btn_speichern.clicked.connect(self._speichere)
        self.btn_test.clicked.connect(self._sende_test)
        self.btn_schliessen.clicked.connect(self.reject)
        self.zeige(bild)

    # --- Aufbau ---------------------------------------------------------------------------

    def _ueberschrift(self, text: str) -> None:
        label = QLabel(text)
        label.setFont(schrift(fett=True))
        self._spalte.addWidget(label)

    def _baue_kaesten(self, namen: tuple[str, ...]) -> None:
        for k in self._kaesten:
            self._kasten_spalte.removeWidget(k)
            k.hide()
            k.setParent(None)
            k.deleteLater()
        self._kaesten = []
        for i, name in enumerate(namen):
            kasten = QCheckBox(name)
            kasten.setObjectName(f"chk_empfaenger_{i}")
            kasten.setAccessibleName(f"Empfänger {name}")
            kasten.toggled.connect(self._kasten_gewechselt)
            self._kasten_spalte.addWidget(kasten)
            self._kaesten.append(kasten)
        self._namen = namen

    def _baue_kanaele(self, namen: tuple[str, ...]) -> None:
        for label in self._kanal_labels:
            self._kanal_spalte.removeWidget(label)
            label.hide()
            label.setParent(None)
            label.deleteLater()
        self._kanal_labels = []
        for name in namen:
            label = QLabel()
            label.setObjectName(f"ben_kanal_{name}")
            label.setWordWrap(True)
            self._kanal_spalte.addWidget(label)
            self._kanal_labels.append(label)
        self._kanal_namen = namen

    def _tab_reihenfolge(self) -> None:
        kette: list[QWidget] = [
            *self._kaesten,
            self.btn_standard,
            self.btn_keine,
            self.btn_speichern,
            self.btn_test,
            self.tabelle,
            self.btn_schliessen,
        ]
        for vorher, nachher in itertools.pairwise(kette):
            QWidget.setTabOrder(vorher, nachher)

    # --- Anzeige --------------------------------------------------------------------------

    @property
    def bild(self) -> BenachrichtigungsBild | None:
        """Das zuletzt angezeigte Bild."""
        return self._bild

    def kasten_namen(self) -> tuple[str, ...]:
        """Namen der Kontrollkästchen in Reihenfolge."""
        return self._namen

    def zeige(self, bild: BenachrichtigungsBild | None) -> None:
        """Zeigt ``bild`` (idempotent; ändert nichts, wenn sich das Bild nicht geändert hat)."""
        if bild is not None and bild == self._bild and self._kaesten_stimmen(bild):
            return
        self._bild = bild
        if bild is None:
            self._zeige_laden()
            return
        if bild.namen != self._namen:
            self._baue_kaesten(bild.namen)
            self._tab_reihenfolge()
        kanaele = tuple(k.name for k in bild.kanaele)
        if kanaele != self._kanal_namen:
            self._baue_kanaele(kanaele)
        bedienbar = bild.aktiv and bild.adressbuch_fehler is None
        self._zeige_status(bild)
        for kasten in self._kaesten:
            kasten.blockSignals(True)
            kasten.setChecked(kasten.text() in bild.gewaehlt)
            kasten.setEnabled(bedienbar)
            kasten.blockSignals(False)
        self.btn_standard.setEnabled(bedienbar)
        self.btn_keine.setEnabled(bedienbar)
        self._zeige_speichern(bild, bedienbar)
        for label, kanal in zip(self._kanal_labels, bild.kanaele, strict=True):
            label.setText(kanal_zeile(kanal.name, kanal.haengt, kanal.letzte))
        self._zeige_test(bild, bedienbar)
        self._fuelle_tabelle(bild.zustellungen)

    def _kaesten_stimmen(self, bild: BenachrichtigungsBild) -> bool:
        return tuple(k.text() for k in self._kaesten) == bild.namen

    def _zeige_laden(self) -> None:
        self.lbl_status.setText("…")
        self.lbl_status.setProperty("art", "gedaempft")
        self.lbl_status.setVisible(True)
        for knopf in (self.btn_standard, self.btn_keine, self.btn_speichern, self.btn_test):
            knopf.setEnabled(False)
        for kasten in self._kaesten:
            kasten.setEnabled(False)

    def _zeige_status(self, bild: BenachrichtigungsBild) -> None:
        if bild.adressbuch_fehler is not None:
            text = BEN_KEIN_ADRESSBUCH
            self.lbl_status.setToolTip(ohne_adresse(bild.adressbuch_fehler))
        elif not bild.aktiv:
            text = BEN_AUS
            self.lbl_status.setToolTip("")
        else:
            text = ""
            self.lbl_status.setToolTip("")
        self.lbl_status.setProperty("art", "fehler")
        self.lbl_status.setText(f"{t.symbol('warnung')} {text}" if text else "")
        self.lbl_status.setVisible(bool(text))

    def _zeige_speichern(self, bild: BenachrichtigungsBild, bedienbar: bool) -> None:
        aktiv = bedienbar and bild.speicherbar and standard_abweicht(bild)
        self.btn_speichern.setEnabled(aktiv)
        if not bedienbar:
            grund = ""
        elif not bild.speicherbar:
            grund = "Das Adressbuch stammt nicht aus einer Datei."
        elif not standard_abweicht(bild):
            grund = "Die Wahl entspricht bereits dem gespeicherten Standard."
        else:
            grund = "Speichert die gewählten Namen (keine Adressen) als Standard."
        self.btn_speichern.setToolTip(grund)

    def _zeige_test(self, bild: BenachrichtigungsBild, bedienbar: bool) -> None:
        if self._test_laeuft and bild.ausstehend == 0:
            self._test_laeuft = False
            self.lbl_ergebnis.setText(testnachricht_ergebnis_text(self._test_ergebnisse(bild)))
        if self._test_laeuft:
            self.btn_test.setText(BEN_TEST_LAEUFT)
            self.btn_test.setEnabled(False)
            self.btn_test.setToolTip("")
            return
        self.btn_test.setText("Testnachricht senden")
        gewaehlt = bool(bild.gewaehlt)
        self.btn_test.setEnabled(bedienbar and gewaehlt)
        self.btn_test.setToolTip(BEN_KEIN_EMPFAENGER if bedienbar and not gewaehlt else "")

    def _test_ergebnisse(self, bild: BenachrichtigungsBild) -> tuple[Zustellung, ...]:
        return tuple(
            z
            for z in bild.zustellungen
            if z.anlass is Anlass.TEST and z.nummer > self._test_nummer_vorher
        )

    def _fuelle_tabelle(self, zustellungen: tuple[Zustellung, ...]) -> None:
        zeilen = letzte_zustellungen(zustellungen)
        self.tabelle.setRowCount(len(zeilen))
        for r, z in enumerate(zeilen):
            for c, wert in enumerate(zustell_zeile(z)):
                item = QTableWidgetItem(wert)
                if c == len(SPALTEN) - 1 and z.detail:
                    item.setToolTip(ohne_adresse(z.detail))
                self.tabelle.setItem(r, c, item)
        self.tabelle.resizeRowsToContents()

    # --- Bedienung ------------------------------------------------------------------------

    def _aktualisiere_nach_befehl(self) -> None:
        self.zeige(self._kern.benachrichtigung_bild())
        self.geaendert.emit()

    def _kasten_gewechselt(self, _gewaehlt: bool) -> None:
        namen = [k.text() for k in self._kaesten if k.isChecked()]
        try:
            self._kern.waehle_empfaenger(*namen)
        except ValueError as fehler:
            self.lbl_ergebnis.setText(f"{t.symbol('warnung')} {ohne_adresse(str(fehler))}")
        self._aktualisiere_nach_befehl()

    def _waehle_standard(self) -> None:
        self._kern.waehle_standard_empfaenger()
        self._aktualisiere_nach_befehl()

    def _waehle_keine(self) -> None:
        self._kern.waehle_keine_empfaenger()
        self._aktualisiere_nach_befehl()

    def _speichere(self) -> None:
        try:
            self._kern.speichere_standard_empfaenger()
        except ValueError as fehler:
            grund = ohne_adresse(str(fehler)).replace(STANDARD_PRAEFIX, "").strip().rstrip(".")
            self.lbl_speichern.setProperty("art", "fehler")
            self.lbl_speichern.setText(
                f"{t.symbol('warnung')} {STANDARD_PRAEFIX}{grund}. "
                "Die Wahl gilt weiter für diese Sitzung."
            )
            self.standard_nicht_gespeichert.emit(grund)
            return
        bild = self._kern.benachrichtigung_bild()
        self.lbl_speichern.setProperty("art", "")
        self.lbl_speichern.setText(
            f"{t.symbol('fertig')} Standard gespeichert: {namen_text(bild.standard) or 'niemand'}."
        )
        self.standard_gespeichert.emit()
        self._aktualisiere_nach_befehl()

    def _sende_test(self) -> None:
        bild = self._kern.benachrichtigung_bild()
        # Nummern wachsen je Nachricht: Die Testnachricht trägt eine größere Nummer als jede
        # bereits gemeldete Zustellung.
        self._test_nummer_vorher = max((z.nummer for z in bild.zustellungen), default=0)
        self.lbl_ergebnis.setText("")
        try:
            self._kern.sende_testnachricht(warte=False)
        except ValueError as fehler:
            self.lbl_ergebnis.setText(f"{t.symbol('warnung')} {ohne_adresse(str(fehler))}")
            self._aktualisiere_nach_befehl()
            return
        self._test_laeuft = True
        self._aktualisiere_nach_befehl()

    # --- Schließen ------------------------------------------------------------------------

    def setze_rueckfokus(self, widget: QWidget | None) -> None:
        """Setzt das Widget, das beim Schließen den Fokus erhält."""
        self._rueckfokus = widget

    def done(self, r: int) -> None:
        """Schließt den Dialog (auch Esc) und gibt den Fokus an den Aufrufer zurück."""
        super().done(r)
        ziel = self._rueckfokus
        if ziel is not None:
            ziel.window().activateWindow()
            ziel.setFocus(Qt.FocusReason.OtherFocusReason)
