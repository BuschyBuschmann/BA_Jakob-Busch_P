"""Seite der Ansicht 6 „Vergleich“ (R-075 Kennwerttabelle, R-076 MAC), Brief B1.

Dünnes Widgetmodul (Abdeckung nur mit ``pytest -m gui``): Texte, Zustand und Hinweisauswahl
kommen Qt-frei aus :mod:`.anzeige_vergleich`, die Zeilen aus :mod:`.daten_vergleich`. Die Seite
rechnet nichts und startet keinen Auftrag; sie meldet nur Bedienung (Signale) und zeigt an. Links
die Einstellspalte (:data:`~.tokens.BREITE_VERGLEICHSSPALTE_PX`, vertikal scrollbar), rechts
Hinweisband, Fortschrittszeile und die Reiter „Kennwerte“ und „MAC“. Kein Export, keine
Diagramme, keine Urteile.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QAction, QKeySequence, QResizeEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ldv_automation.darstellung.formate import zahl_text
from ldv_automation.gui import tokens as t
from ldv_automation.gui.anzeige import Hinweis
from ldv_automation.gui.anzeige_vergleich import (
    AUSWAHL_MAX,
    FAKTOR_STANDARD,
    TEXT_AUCH_BC,
    TEXT_AUCH_BC_GESPERRT,
    TEXT_HOECHSTENS_DREI,
    TEXT_NICHT_BELEGT,
    TEXT_VERALTET,
    WARN_N_STANDARD,
    VergleichAnsicht,
    paar_text,
    quellen_text,
)
from ldv_automation.gui.daten_auswerten import TabellenZeile
from ldv_automation.gui.daten_vergleich import (
    MAC_HINWEIS_PUNKTE,
    kennwert_kopf_tooltips,
    kennwert_spalten,
    kennwert_zeilen,
    mac_kennzeichen_text,
    mac_spalten,
    mac_zeilen,
)
from ldv_automation.gui.hinweisband import Hinweisband
from ldv_automation.gui.stil import schrift
from ldv_automation.gui.tabellen_auswerten import ZEILENHOEHE_PX, TabellenBereich

if TYPE_CHECKING:
    from ldv_automation.auswertung.jobs import VergleichErgebnis

__all__ = ["FesteSpalteBereich", "VergleichSeite"]


class FesteSpalteBereich(TabellenBereich):
    """Tabelle, deren erste Spalte („Nr“) beim horizontalen Scrollen stehen bleibt.

    ``TabellenBereich`` kann das nicht; hier liegt eine zweite, schmale Ansicht (nur Spalte 0)
    über der ersten. Beide teilen Modell und Auswahl; die vertikale Bildlaufleiste ist gemeinsam,
    sodass Zeilen deckungsgleich bleiben. Ein Klick auf den Kopf von „Nr“ sortiert wie in der
    Haupttabelle.
    """

    def __init__(self, name: str, spalten: Sequence[str], parent: QWidget | None = None) -> None:
        super().__init__(name, spalten, parent)
        haupt = self.tabelle
        haupt.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.fest = QTableView(haupt)
        self.fest.setObjectName(f"{name}_nr")
        self.fest.setAccessibleName("Spalte Nr, bleibt beim Scrollen stehen")
        self.fest.setModel(haupt.model())
        self.fest.setSelectionModel(haupt.selectionModel())
        # Rein spiegelnde Overlay-Tabelle: Mausklick gibt den Fokus an die Haupttabelle weiter,
        # per Tab ist sie nicht erreichbar (Tastaturbedienung läuft ausschließlich über ``haupt``).
        self.fest.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.fest.setFocusProxy(haupt)
        self.fest.setFrameShape(QFrame.Shape.NoFrame)
        self.fest.setStyleSheet(f"QTableView {{ border-right: 1px solid {t.C_LINIE}; }}")
        self.fest.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.fest.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.fest.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.fest.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.fest.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.fest.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.fest.verticalHeader().setVisible(False)
        self.fest.verticalHeader().setDefaultSectionSize(ZEILENHOEHE_PX)
        self.fest.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.fest.horizontalHeader().setSortIndicatorShown(True)
        self.fest.horizontalHeader().setSectionsClickable(True)
        self.fest.setFont(schrift(mono=False))
        haupt.viewport().stackUnder(self.fest)
        kopf = haupt.horizontalHeader()
        kopf.sectionResized.connect(self._fest_aktualisieren)
        kopf.sortIndicatorChanged.connect(self._indikator_nachziehen)
        self.fest.horizontalHeader().sectionClicked.connect(self._nr_sortieren)
        haupt.verticalScrollBar().valueChanged.connect(self.fest.verticalScrollBar().setValue)
        self.fest.verticalScrollBar().valueChanged.connect(haupt.verticalScrollBar().setValue)
        haupt.model().modelReset.connect(self._fest_aktualisieren)
        haupt.model().layoutChanged.connect(self._fest_aktualisieren)
        haupt.installEventFilter(self)
        self.fest.hide()

    def _indikator_nachziehen(self, spalte: int, ordnung: Qt.SortOrder) -> None:
        """Zeigt den Sortierpfeil auch am Kopf der festen Spalte."""
        self.fest.horizontalHeader().setSortIndicator(spalte, ordnung)

    def _nr_sortieren(self, spalte: int) -> None:
        kopf = self.tabelle.horizontalHeader()
        absteigend = (
            kopf.sortIndicatorSection() == spalte
            and kopf.sortIndicatorOrder() == Qt.SortOrder.AscendingOrder
        )
        self.tabelle.sortByColumn(
            spalte, Qt.SortOrder.DescendingOrder if absteigend else Qt.SortOrder.AscendingOrder
        )

    def _fest_aktualisieren(self, *_args: object) -> None:
        """Passt Breite, Lage und Sichtbarkeit der festen Spalte an die Haupttabelle an."""
        haupt = self.tabelle
        spalten = haupt.model().columnCount()
        for c in range(spalten):
            self.fest.setColumnHidden(c, c != 0)
        sichtbar = spalten > 0 and self.currentIndex() == 1
        self.fest.setVisible(sichtbar)
        if not sichtbar:
            return
        breite = haupt.columnWidth(0)
        self.fest.setColumnWidth(0, breite)
        rand = haupt.frameWidth()
        self.fest.setGeometry(
            haupt.verticalHeader().width() + rand,
            rand,
            breite,
            haupt.viewport().height() + haupt.horizontalHeader().height(),
        )
        self.fest.raise_()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802  # Qt-Name
        """Hält die feste Spalte bei Größenänderung und Anzeigen der Haupttabelle aktuell."""
        if watched is self.tabelle and event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._fest_aktualisieren()
        return super().eventFilter(watched, event)

    def setze(self, zeilen: Sequence[TabellenZeile], leer_text: str) -> None:
        """Wie :meth:`TabellenBereich.setze`; danach liegt die feste Spalte wieder passend."""
        super().setze(zeilen, leer_text)
        self._fest_aktualisieren()


_QWIDGETSIZE_MAX = 16777215  # Qt: QWIDGETSIZE_MAX (keine Höhenbegrenzung)


class _VergleichBand(Hinweisband):
    """Hinweisband mit Mindesthöhe statt fester Höhe (langer Grund und Knopf umbrechen)."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(t.HOEHE_HINWEISBAND_PX)
        self.setMaximumHeight(_QWIDGETSIZE_MAX)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        """Passt die Mindesthöhe an den umbrochenen Text an."""
        super().resizeEvent(event)
        self._hoehe_anpassen()

    def zeige(self, hinweis: Hinweis | None) -> bool:
        """Zeigt ``hinweis`` und passt die Höhe an (``True`` bei geändertem Fall)."""
        geaendert = super().zeige(hinweis)
        self._hoehe_anpassen()
        return geaendert

    def _hoehe_anpassen(self) -> None:
        breite = self.text.width()
        noetig = max(t.HOEHE_HINWEISBAND_PX, self.text.heightForWidth(breite) + 12)
        if noetig != self.minimumHeight():
            self.setMinimumHeight(noetig)
            self.updateGeometry()


class VergleichSeite(QWidget):
    """Ansicht 6: Einstellspalte links, Hinweisband, Fortschritt und Ergebnisse rechts.

    Signals
    -------
    berechnen_geklickt, abbrechen_geklickt, wiederholen_geklickt
        „Berechnen“, „Abbrechen“ bzw. Esc, „Erneut versuchen“ im Fehlerband.
    eingabe_geaendert
        Auswahl der Messungen, „Auch B gegen C“ oder ein Parameter wurde geändert.
    """

    berechnen_geklickt = Signal()
    abbrechen_geklickt = Signal()
    wiederholen_geklickt = Signal()
    eingabe_geaendert = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("vergleich_seite")
        self._eintraege: tuple[tuple[int, str], ...] = ()
        self._kaesten: dict[int, QCheckBox] = {}
        self._reihenfolge: list[int] = []
        self._auswahl_aktiv = True
        self._ergebnis: VergleichErgebnis | None = None
        self._ergebnis_gezeigt: object = None
        self._paare_im_combo: tuple[tuple[int, int], ...] = ()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(t.FENSTERRAND_PX, 8, t.FENSTERRAND_PX, 8)
        layout.setSpacing(12)
        layout.addWidget(self._baue_spalte())
        layout.addWidget(self._baue_rechts(), 1)
        self._esc = QAction("Berechnung abbrechen", self)
        self._esc.setObjectName("act_vergleich_abbrechen")
        self._esc.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        self._esc.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._esc.setEnabled(False)
        self._esc.triggered.connect(self.abbrechen_geklickt)
        self.addAction(self._esc)
        self.zeige_ergebnis(None, "")
        self._aktualisiere_auswahl()

    # --- Aufbau ----------------------------------------------------------------------------

    @staticmethod
    def _titel(text: str) -> QLabel:
        titel = QLabel(text)
        titel.setFont(schrift(fett=True))
        return titel

    @staticmethod
    def _text(text: str, name: str, *, art: str = "gedaempft") -> QLabel:
        label = QLabel(text)
        label.setObjectName(name)
        label.setProperty("art", art)
        label.setWordWrap(True)
        return label

    def _eingabe(self, name: str, text: str, beschriftung: str) -> QLineEdit:
        feld = QLineEdit(text)
        feld.setObjectName(name)
        feld.setAccessibleName(beschriftung)
        feld.setMinimumHeight(t.EINGABE_HOEHE_PX)
        feld.setMaximumWidth(96)
        feld.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        feld.textChanged.connect(self._eingabe_text_geaendert)
        return feld

    def _baue_spalte(self) -> QScrollArea:
        spalte = QScrollArea()
        spalte.setObjectName("vergleich_spalte")
        spalte.setFixedWidth(t.BREITE_VERGLEICHSSPALTE_PX)
        spalte.setWidgetResizable(True)
        spalte.setFrameShape(QFrame.Shape.NoFrame)
        spalte.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        spalte.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        inhalt = QWidget()
        inhalt.setObjectName("vergleich_spalte_inhalt")
        v = QVBoxLayout(inhalt)
        v.setContentsMargins(0, 0, 8, 0)
        v.setSpacing(6)

        v.addWidget(self._titel("Messungen"))
        self._kasten_layout = QVBoxLayout()
        self._kasten_layout.setSpacing(2)
        v.addLayout(self._kasten_layout)
        self.chk_auch_bc = QCheckBox(TEXT_AUCH_BC.format(b="B", c="C"))
        self.chk_auch_bc.setObjectName("chk_auch_bc")
        self.chk_auch_bc.setAccessibleName("Auch B gegen C berechnen")
        self.chk_auch_bc.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.chk_auch_bc.toggled.connect(lambda _an: self.eingabe_geaendert.emit())
        v.addWidget(self.chk_auch_bc)

        v.addWidget(self._titel("Parameter"))
        v.addWidget(self._text("Δf_tol als Faktor", "lbl_df_faktor", art=""))
        zeile = QHBoxLayout()
        self.edit_df_faktor = self._eingabe("edit_df_faktor", FAKTOR_STANDARD, "Δf_tol als Faktor")
        self.lbl_df_hz = QLabel()
        self.lbl_df_hz.setObjectName("lbl_df_hz")
        zeile.addWidget(self.edit_df_faktor)
        zeile.addWidget(self.lbl_df_hz, 1)
        v.addLayout(zeile)
        self.lbl_faktor_nicht_belegt = self._text(TEXT_NICHT_BELEGT, "lbl_faktor_nicht_belegt")
        self.lbl_faktor_fehler = self._text("", "lbl_faktor_fehler", art="fehler")
        v.addWidget(self.lbl_faktor_nicht_belegt)
        v.addWidget(self.lbl_faktor_fehler)

        v.addWidget(self._text("MAC-Warnung unter N Punkten", "lbl_warn_n", art=""))
        self.edit_warn_n = self._eingabe(
            "edit_warn_n", WARN_N_STANDARD, "MAC-Warnung unter N Punkten"
        )
        warn_zeile = QHBoxLayout()
        warn_zeile.addWidget(self.edit_warn_n)
        warn_zeile.addStretch(1)
        v.addLayout(warn_zeile)
        self.lbl_warn_nicht_belegt = self._text(TEXT_NICHT_BELEGT, "lbl_warn_nicht_belegt")
        self.lbl_warn_fehler = self._text("", "lbl_warn_fehler", art="fehler")
        v.addWidget(self.lbl_warn_nicht_belegt)
        v.addWidget(self.lbl_warn_fehler)
        for fehler in (self.lbl_faktor_fehler, self.lbl_warn_fehler):
            fehler.setVisible(False)
        v.addWidget(
            self._text("Ab 2 gemeinsamen Punkten wird ein MAC berechnet", "lbl_mac_ab_zwei")
        )

        self.lbl_quellen = self._text(quellen_text(None), "lbl_quellen")
        self.lbl_quellen.setAccessibleName("Kanalpaar, Quelle der Formen und Passpunkte")
        v.addWidget(self.lbl_quellen)

        self.btn_berechnen = QPushButton("&Berechnen")
        self.btn_berechnen.setObjectName("btn_vergleich_berechnen")
        self.btn_berechnen.setAccessibleName("Vergleich berechnen")
        self.btn_berechnen.setProperty("art", "primaer")
        # Alt+A statt Alt+B: „Berechnen“ belegt Alt+B schon (derselbe Buchstabe im Brief B1)
        self.btn_abbrechen = QPushButton("&Abbrechen")
        self.btn_abbrechen.setObjectName("btn_vergleich_abbrechen")
        self.btn_abbrechen.setAccessibleName("Berechnung abbrechen")
        for knopf in (self.btn_berechnen, self.btn_abbrechen):
            knopf.setAutoDefault(False)
            knopf.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.btn_berechnen.clicked.connect(self.berechnen_geklickt)
        self.btn_abbrechen.clicked.connect(self.abbrechen_geklickt)
        knoepfe = QHBoxLayout()
        knoepfe.addWidget(self.btn_berechnen)
        knoepfe.addWidget(self.btn_abbrechen)
        v.addLayout(knoepfe)
        v.addStretch(1)
        spalte.setWidget(inhalt)
        self.spalte = spalte
        return spalte

    def _baue_rechts(self) -> QWidget:
        rechts = QWidget()
        rechts.setObjectName("vergleich_rechts")
        rechts.setMinimumWidth(240)
        v = QVBoxLayout(rechts)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)

        self.band = _VergleichBand()
        self.band.setObjectName("vergleich_band")
        self.band.setAccessibleName("Hinweis zum Vergleich")
        self.band.text.setWordWrap(True)
        self.band.knopf_geklickt.connect(self._band_geklickt)
        v.addWidget(self.band)

        fortschritt = QFrame()
        fortschritt.setObjectName("vergleich_fortschritt")
        fortschritt.setFixedHeight(t.HOEHE_FORTSCHRITT_PX)
        f = QHBoxLayout(fortschritt)
        f.setContentsMargins(0, 0, 0, 0)
        self.balken = QProgressBar()
        self.balken.setObjectName("balken_vergleich")
        self.balken.setRange(0, 0)
        self.balken.setTextVisible(False)
        self.balken.setFixedWidth(160)
        self.balken.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.balken.setAccessibleName("Berechnung läuft")
        self.balken.setVisible(False)
        self.lbl_fortschritt = QLabel()
        self.lbl_fortschritt.setObjectName("lbl_vergleich_fortschritt")
        self.lbl_fortschritt.setAccessibleName("Stand der Berechnung")
        self.lbl_fortschritt.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        f.addWidget(self.balken)
        f.addWidget(self.lbl_fortschritt, 1)
        v.addWidget(fortschritt)

        self.lbl_ks_hinweis = QLabel()
        self.lbl_ks_hinweis.setObjectName("lbl_vergleich_ks")
        self.lbl_ks_hinweis.setAccessibleName("Hinweis zum lokalen KS im Vergleich")
        self.lbl_ks_hinweis.setWordWrap(True)
        self.lbl_ks_hinweis.setVisible(False)
        v.addWidget(self.lbl_ks_hinweis)

        self.lbl_veraltet = QLabel(f"{t.symbol('geaendert')} {TEXT_VERALTET}")
        self.lbl_veraltet.setObjectName("lbl_vergleich_veraltet")
        self.lbl_veraltet.setProperty("art", "gedaempft")
        self.lbl_veraltet.setWordWrap(True)
        self.lbl_veraltet.setVisible(False)
        v.addWidget(self.lbl_veraltet)

        self.reiter = QTabWidget()
        self.reiter.setObjectName("reiter_vergleich")
        self.reiter.tabBar().setAccessibleName("Vergleich: Kennwerte oder MAC")
        self.reiter.tabBar().setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.tabelle_kennwerte = FesteSpalteBereich("tabelle_kennwerte", ("Nr",))
        self.tabelle_kennwerte.tabelle.setAccessibleName("Kennwerttabelle")
        self.reiter.addTab(self.tabelle_kennwerte, "Kennwerte")

        mac_seite = QWidget()
        mac_seite.setObjectName("vergleich_mac_seite")
        m = QVBoxLayout(mac_seite)
        m.setContentsMargins(0, 6, 0, 0)
        m.setSpacing(6)
        self.combo_paar = QComboBox()
        self.combo_paar.setObjectName("combo_vergleich_paar")
        self.combo_paar.setAccessibleName("Messungspaar für die MAC-Matrix")
        self.combo_paar.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.combo_paar.currentIndexChanged.connect(self._paar_gewaehlt)
        self.combo_paar.setEnabled(False)
        m.addWidget(self.combo_paar)
        self.tabelle_mac = TabellenBereich("tabelle_mac", ("",))
        self.tabelle_mac.tabelle.setAccessibleName("MAC-Matrix")
        self.tabelle_mac.tabelle.setSortingEnabled(False)  # MAC-Matrix ist nicht sortierbar
        self.tabelle_mac.tabelle.horizontalHeader().setSortIndicatorShown(False)
        m.addWidget(self.tabelle_mac, 1)
        self.lbl_mac_punkte = QLabel()
        self.lbl_mac_punkte.setObjectName("lbl_mac_punkte")
        self.lbl_mac_punkte.setWordWrap(True)
        self.lbl_mac_kennzeichen = QLabel()
        self.lbl_mac_kennzeichen.setObjectName("lbl_mac_kennzeichen")
        self.lbl_mac_kennzeichen.setWordWrap(True)
        m.addWidget(self.lbl_mac_punkte)
        m.addWidget(self.lbl_mac_kennzeichen)
        self.reiter.addTab(mac_seite, "MAC")
        v.addWidget(self.reiter, 1)
        return rechts

    # --- Bedienung -------------------------------------------------------------------------

    def _band_geklickt(self, schluessel: str) -> None:
        if schluessel == "wiederholen":
            self.wiederholen_geklickt.emit()

    def _eingabe_text_geaendert(self, _text: str) -> None:
        self.eingabe_geaendert.emit()

    def _kasten_geaendert(self, messung_id: int, an: bool) -> None:
        if an and messung_id not in self._reihenfolge:
            self._reihenfolge.append(messung_id)
        elif not an and messung_id in self._reihenfolge:
            self._reihenfolge.remove(messung_id)
        self._aktualisiere_auswahl()
        self.eingabe_geaendert.emit()

    def _paar_gewaehlt(self, _index: int) -> None:
        self._zeige_mac_paar()

    # --- Messungen -------------------------------------------------------------------------

    def setze_messungen(self, eintraege: Sequence[tuple[int, str]]) -> None:
        """Zeigt die bereiten Messungen ``(Kennung, Kurzname)`` als Kontrollkästchen.

        Gewählte Messungen bleiben gewählt (samt Reihenfolge), sofern es sie noch gibt.
        """
        neu = tuple(eintraege)
        if tuple(i for i, _ in neu) != tuple(self._kaesten):
            while self._kasten_layout.count():
                item = self._kasten_layout.takeAt(0)
                w = item.widget() if item is not None else None
                if w is not None:
                    w.hide()
                    w.setParent(None)
                    w.deleteLater()
            self._kaesten = {}
            self._reihenfolge = [i for i in self._reihenfolge if i in {k for k, _ in neu}]
            for ident, name in neu:
                kasten = QCheckBox(name)
                kasten.setObjectName(f"chk_vergleich_{ident}")
                kasten.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                kasten.setChecked(ident in self._reihenfolge)
                kasten.toggled.connect(lambda an, i=ident: self._kasten_geaendert(i, an))
                self._kasten_layout.addWidget(kasten)
                self._kaesten[ident] = kasten
        self._eintraege = neu
        self._aktualisiere_auswahl()

    def _name(self, ident: int) -> str:
        return next((n for i, n in self._eintraege if i == ident), "")

    def _aktualisiere_auswahl(self) -> None:
        """Beschriftung (Bezug), Sperre ab drei Gewählten und „Auch B gegen C“."""
        voll = len(self._reihenfolge) >= AUSWAHL_MAX
        for ident, kasten in self._kaesten.items():
            name = self._name(ident)
            bezug = bool(self._reihenfolge) and self._reihenfolge[0] == ident
            kasten.setText(f"{name} (Bezug)" if bezug else name)
            kasten.setAccessibleName(f"Messung {name} vergleichen" + (", Bezug" if bezug else ""))
            gesperrt = voll and ident not in self._reihenfolge
            kasten.setEnabled(self._auswahl_aktiv and not gesperrt)
            kasten.setToolTip(TEXT_HOECHSTENS_DREI if gesperrt else "")
        drei = len(self._reihenfolge) == AUSWAHL_MAX
        if drei:
            b, c = self._name(self._reihenfolge[1]), self._name(self._reihenfolge[2])
            self.chk_auch_bc.setText(TEXT_AUCH_BC.format(b=b, c=c))
            self.chk_auch_bc.setAccessibleName(f"Auch {b} gegen {c} berechnen")
        self.chk_auch_bc.setEnabled(self._auswahl_aktiv and drei)
        self.chk_auch_bc.setToolTip("" if drei else TEXT_AUCH_BC_GESPERRT)

    def gewaehlte_ids(self) -> tuple[int, ...]:
        """Kennungen der gewählten Messungen in Wahlreihenfolge (die erste ist der Bezug)."""
        return tuple(self._reihenfolge)

    def auch_bc(self) -> bool:
        """„Auch B gegen C“ ist angehakt und wirksam (genau drei gewählte)."""
        return self.chk_auch_bc.isChecked() and len(self._reihenfolge) == AUSWAHL_MAX

    def faktor_text(self) -> str:
        """Eingabe des Δf_tol-Faktors."""
        return self.edit_df_faktor.text()

    def warn_n_text(self) -> str:
        """Eingabe der MAC-Warnschwelle."""
        return self.edit_warn_n.text()

    def setze_feldfehler(self, faktor: str, warn_n: str) -> None:
        """Fehlertext am Feld (leer = gültig); das Feld trägt dann die Fehlerrahmen-Eigenschaft."""
        for feld, label, text in (
            (self.edit_df_faktor, self.lbl_faktor_fehler, faktor),
            (self.edit_warn_n, self.lbl_warn_fehler, warn_n),
        ):
            label.setText(f"{t.symbol('fehler')} {text}" if text else "")
            label.setVisible(bool(text))
            feld.setProperty("fehler", "true" if text else "false")
            feld.style().unpolish(feld)
            feld.style().polish(feld)
            feld.setToolTip(text)

    def setze_kanalpaar(self, paar: tuple[str, str] | None) -> None:
        """Textzeile „Kanalpaar … · Formen aus: cph · Passpunkte: keine“ (nur Anzeige)."""
        self.lbl_quellen.setText(quellen_text(paar))

    # --- Anzeige ---------------------------------------------------------------------------

    def zeige_ansicht(self, ansicht: VergleichAnsicht) -> None:
        """Übernimmt Bedienbarkeit, Fortschritt, Hinweis und „veraltet“."""
        self._auswahl_aktiv = ansicht.auswahl_aktiv
        self._aktualisiere_auswahl()
        for feld in (self.edit_df_faktor, self.edit_warn_n):
            feld.setEnabled(ansicht.auswahl_aktiv)
        self.btn_berechnen.setEnabled(ansicht.berechnen.aktiv)
        self.btn_berechnen.setToolTip(
            "Vergleich berechnen" if ansicht.berechnen.aktiv else ansicht.berechnen.grund
        )
        self.btn_abbrechen.setEnabled(ansicht.abbrechen_aktiv)
        self.btn_abbrechen.setToolTip("Berechnung abbrechen (Esc)")
        self._esc.setEnabled(ansicht.abbrechen_aktiv)
        self.balken.setVisible(ansicht.laeuft)
        self.lbl_fortschritt.setText(ansicht.fortschritt_text)
        self.lbl_fortschritt.setToolTip(ansicht.fortschritt_text)
        self.band.zeige(ansicht.hinweis)
        self.lbl_veraltet.setVisible(ansicht.veraltet)

    def setze_ks_hinweis(self, text: str) -> None:
        """Zeigt, warum die KS-Spalten fehlen, obwohl das lokale KS an ist (leer = kein Hinweis)."""
        self.lbl_ks_hinweis.setText(f"{t.symbol('warnung')} {text}" if text else "")
        self.lbl_ks_hinweis.setToolTip(text)
        self.lbl_ks_hinweis.setVisible(bool(text))

    def setze_df_hz(self, text: str) -> None:
        """Zeigt „= {x} Hz“ neben dem Faktor (leer ohne gültiges Ergebnis)."""
        self.lbl_df_hz.setText(text)

    def zeige_ergebnis(self, ergebnis: VergleichErgebnis | None, leer_text: str) -> None:
        """Füllt die Tabellen (nur wenn das Ergebnis wechselt) bzw. zeigt ``leer_text``."""
        if ergebnis is None:
            self._ergebnis = None
            self._ergebnis_gezeigt = None
            self.tabelle_kennwerte.setze_spalten(("Nr",))
            self.tabelle_kennwerte.setze((), leer_text)
            self.tabelle_mac.setze_spalten(("",))
            self.tabelle_mac.setze((), leer_text)
            self._paare_im_combo = ()
            self.combo_paar.blockSignals(True)
            self.combo_paar.clear()
            self.combo_paar.blockSignals(False)
            self.combo_paar.setEnabled(False)
            self.lbl_mac_punkte.setText("")
            self.lbl_mac_kennzeichen.setText("")
            return
        if ergebnis is self._ergebnis_gezeigt:
            return
        self._ergebnis = ergebnis
        self._ergebnis_gezeigt = ergebnis
        tabelle = ergebnis.tabelle
        mit_ks = ergebnis.ks is not None  # Spalten „Amplitude lokal“, „n lokal“ (R-070)
        self.tabelle_kennwerte.setze_spalten(
            kennwert_spalten(tabelle.namen, mit_ks=mit_ks),
            kennwert_kopf_tooltips(tabelle.namen, mit_ks=mit_ks),
        )
        self.tabelle_kennwerte.setze(
            kennwert_zeilen(tabelle, mit_ks=mit_ks), "Keine Moden gefunden."
        )
        self._paare_im_combo = ergebnis.paare
        self.combo_paar.blockSignals(True)
        self.combo_paar.clear()
        for x, y in ergebnis.paare:
            self.combo_paar.addItem(paar_text(ergebnis.namen, x, y))
        self.combo_paar.setCurrentIndex(0)
        self.combo_paar.blockSignals(False)
        self.combo_paar.setEnabled(len(ergebnis.paare) > 1)
        self._zeige_mac_paar()

    def _zeige_mac_paar(self) -> None:
        ergebnis = self._ergebnis
        i = self.combo_paar.currentIndex()
        if ergebnis is None or not 0 <= i < len(ergebnis.mac):
            return
        paar = ergebnis.mac[i]
        self.tabelle_mac.setze_spalten(mac_spalten(paar, ergebnis.namen))
        self.tabelle_mac.setze(mac_zeilen(paar), "Keine Moden gefunden.")
        self.lbl_mac_punkte.setText(
            MAC_HINWEIS_PUNKTE.format(n=paar.n_gemeinsam, n_frei=paar.n_freiheitsgrade)
        )
        kennzeichen = mac_kennzeichen_text(paar.kennzeichen)
        self.lbl_mac_kennzeichen.setText(f"Kennzeichen: {kennzeichen}" if kennzeichen else "")

    def df_hz_text(self, ergebnis: VergleichErgebnis) -> str:
        """„= {x} Hz“ aus ``tabelle.df_tol_hz`` (Dezimalkomma)."""
        return f"= {zahl_text(ergebnis.tabelle.df_tol_hz, 3)} Hz"

    # --- Tab-Reihenfolge -------------------------------------------------------------------

    def tab_kette(self) -> list[QWidget]:
        """Messungen, Parameter, Berechnen, Abbrechen, Reiter, Tabellen (Brief B1, UI-16)."""
        kette: list[QWidget] = list(self._kaesten.values())
        kette += [
            self.chk_auch_bc,
            self.edit_df_faktor,
            self.edit_warn_n,
            self.btn_berechnen,
            self.btn_abbrechen,
            self.reiter.tabBar(),
            self.tabelle_kennwerte.tabelle,
            self.combo_paar,
            self.tabelle_mac.tabelle,
        ]
        return kette
