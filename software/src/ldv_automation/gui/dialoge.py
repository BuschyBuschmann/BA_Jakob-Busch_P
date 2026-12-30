"""Dialoge der Oberfläche (Brief P3, Abschnitte 3.7 bis 3.13).

Die Dialoge werden hier nur gebaut; ausgeführt (``exec``) werden sie im Hauptfenster über
eine austauschbare Methode, damit Tests sie ohne modale Schleife bedienen können. Kein
Dialog der Gefahr-Klasse hat den Gefahr-Knopf als Standard.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractButton,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ldv_automation.gui import tokens as t
from ldv_automation.gui.anregungsleiste import grenze_aus_eingabe
from ldv_automation.gui.anzeige import (
    TOOLTIP_NR_SPALTE,
    VoraussetzungZeile,
    diagnose_text,
    generator_warnung,
    geraet_generator_text,
    grenze_hinweis,
    konfiguration_text,
    messpunkte_text,
    start_anzahl_text,
    start_tooltip,
    start_zeile,
)
from ldv_automation.gui.stil import schrift
from ldv_automation.sitzung import (
    GeraeteDiagnose,
    GeraeteInfo,
    GeraeteStand,
    StartVorschau,
    start_anregung_problem,
)

BESTAETIGUNGSWORT = "MESSEN"
"""Text, der im Dialog „Durchgang starten“ exakt einzutippen ist (Brief 3.9)."""

START_BREITE_PX, START_HOEHE_PX = 860, 480
"""Anfangsgröße des Dialogs „Durchgang starten“."""
START_HOEHE_MIT_GRENZE_PX = 580
"""Anfangshöhe mit dem Feld „Amplitudengrenze“, damit die Tabelle lesbar bleibt."""

EINSTELLUNGEN_MIN_BREITE_PX = 480
"""Mindestbreite des Dialogs „Einstellungen“ (K-U5b: Pfade und Meldungen lesbar)."""

LIMIT_MAX_S = 864_000
"""Obergrenze des Felds Standard-Zeitlimit (10 Tage); nur Eingabegrenze des Felds."""


def _titel(text: str) -> QLabel:
    label = QLabel(text)
    label.setFont(schrift(t.SCHRIFT_PT_TITEL, fett=True))
    label.setWordWrap(True)
    return label


def frage(
    parent: QWidget | None,
    titel: str,
    text: str,
    ja_text: str,
    nein_text: str,
    *,
    ja_gefahr: bool = False,
    symbol: QMessageBox.Icon = QMessageBox.Icon.Question,
) -> tuple[QMessageBox, QAbstractButton]:
    """Ja/Nein-Frage mit sicherem Standardknopf (``nein_text``; auch Esc).

    Returns
    -------
    tuple
        ``(box, ja_knopf)``; nach ``exec`` gilt die Frage als bejaht, wenn
        ``box.clickedButton() is ja_knopf``.
    """
    box = QMessageBox(parent)
    box.setIcon(symbol)
    box.setWindowTitle(titel)
    box.setText(text)
    rolle = (
        QMessageBox.ButtonRole.DestructiveRole if ja_gefahr else QMessageBox.ButtonRole.AcceptRole
    )
    ja = box.addButton(ja_text, rolle)
    ja.setObjectName("btn_dialog_ja")
    nein = box.addButton(nein_text, QMessageBox.ButtonRole.RejectRole)
    nein.setObjectName("btn_dialog_nein")
    box.setDefaultButton(nein)
    box.setEscapeButton(nein)
    if ja_gefahr:
        ja.setProperty("art", "gefahr")
    return box, ja


def abbrechen_dialog(
    parent: QWidget | None, *, messung_laeuft: bool
) -> tuple[QMessageBox, QAbstractButton]:
    """Dialog 3.12 „Durchgang abbrechen?“ mit Standard und Fokus auf dem sicheren Knopf."""
    if messung_laeuft:
        text = (
            "Die laufende Messung wird sofort gestoppt. Schon gemessene Punkte bleiben in der "
            "Messdatei, sofern es sie gibt (in der Vorbereitung noch nicht). Nicht gestartete "
            "Messungen bleiben wartend."
        )
        sicher = "Weiter messen"
    else:
        text = "Der Durchgang wird beendet. Nicht gestartete Messungen bleiben wartend."
        sicher = "Zurück"
    box, ja = frage(
        parent,
        "Durchgang abbrechen?",
        text,
        "Durchgang abbrechen",
        sicher,
        ja_gefahr=True,
        symbol=QMessageBox.Icon.Warning,
    )
    box.setObjectName("dialog_abbrechen")
    return box, ja


def trockenlauf_dialog(
    parent: QWidget | None, *, prozess_warnung: str | None = None
) -> tuple[QMessageBox, QAbstractButton]:
    """Hinweisdialog vor einem Trockenlauf (Brief 3.9); optional mit Prozesswarnung (R-002)."""
    box, ja = frage(
        parent,
        "Trockenlauf starten",
        "Ein Trockenlauf ändert die aktuellen PSV-Einstellungen. Es wird nicht gescannt.",
        "Trockenlauf starten",
        "Abbrechen",
        symbol=QMessageBox.Icon.Information,
    )
    box.setObjectName("dialog_trockenlauf")
    if prozess_warnung:
        box.setInformativeText(f"{t.symbol('warnung')} {prozess_warnung}")
    return box, ja


class MessenFreischaltenDialog(QDialog):
    """Dialog 3.8 „Messen freischalten“; die Voraussetzungen kommen aus der Sitzung."""

    def __init__(self, zeilen: Sequence[VoraussetzungZeile], parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("dialog_freischalten")
        self.setWindowTitle("Messen freischalten")
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.addWidget(_titel("Messen freischalten"))
        einleitung = QLabel(
            "Damit werden echte Messungen an der PSV möglich. Jeder Durchgang braucht danach "
            "eine eigene Bestätigung."
        )
        einleitung.setWordWrap(True)
        layout.addWidget(einleitung)
        for i, z in enumerate(zeilen):
            zeichen = t.symbol("fertig") if z.erfuellt else t.symbol("fehler")
            zeile = QLabel(f"{zeichen} {z.text}")
            zeile.setObjectName(f"voraussetzung_{i}")
            zeile.setToolTip(z.detail)
            zeile.setProperty("art", "" if z.erfuellt else "fehler")
            layout.addWidget(zeile)
            if not z.erfuellt:
                abhilfe = QLabel(f"{z.detail}. {z.abhilfe}")
                abhilfe.setObjectName(f"abhilfe_{i}")
                abhilfe.setProperty("art", "gedaempft")
                abhilfe.setWordWrap(True)
                abhilfe.setContentsMargins(20, 0, 0, 0)
                layout.addWidget(abhilfe)
        knoepfe = QDialogButtonBox()
        self.btn_abbrechen = knoepfe.addButton("Abbrechen", QDialogButtonBox.ButtonRole.RejectRole)
        self.btn_abbrechen.setObjectName("btn_freischalten_abbrechen")
        self.btn_freischalten = knoepfe.addButton(
            "Freischalten", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.btn_freischalten.setObjectName("btn_freischalten")
        self.btn_freischalten.setAutoDefault(False)
        self.btn_abbrechen.setDefault(True)
        alle = bool(zeilen) and all(z.erfuellt for z in zeilen)
        self.btn_freischalten.setEnabled(alle)
        if not alle:
            self.btn_freischalten.setToolTip("Nicht alle Voraussetzungen sind erfüllt.")
        knoepfe.accepted.connect(self.accept)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)
        self.btn_abbrechen.setFocus()


class DurchgangStartenDialog(QDialog):
    """Dialog 3.9 „Durchgang starten: echte Messung“ (Schnappschuss zum Startzeitpunkt).

    ``prozess_warnung`` (R-002, B3a) ist der Warntext der Prozessprüfung (mehrere PSV-Prozesse,
    Prozessliste nicht lesbar); ohne Anlass ``None``. Die Zeile blockiert den Start nie.

    Alle Angaben kommen aus dem Zustandsbild der Sitzung (``start_vorschau`` je wartender
    Messung, ``geraete_stand``). Messpunkte und Generator sind nur bekannt, wenn die ``.set``
    in dieser Sitzung geladen und danach gelesen wurde; sonst steht „unbekannt“. Die rote
    Warnzeile erscheint, wenn ein Generator aktiv oder sein Zustand unbekannt ist.
    Abweichung vom Brief: zusätzliche Tabellenspalte „Generator“ je Messung.

    Amplitudengrenze (Nutzerentscheid 2026-12-30): Ist ein Generator aktiv oder unbekannt,
    erscheint ein leeres Feld (nie vorbelegt). Bei aktivem Generator ist es Pflicht, bei
    unbekanntem heißt leer „keine Anregung vorgesehen“ (:meth:`amplitudengrenze_v` ist ``None``).
    Eine ungültige Eingabe oder eine Grenze unter einer bekannten Amplitude sperrt den Start; der
    Grund steht neben dem Feld. Maßgeblich bleibt das Zurücklesen vor jedem Scan.

    Die Zeile „Benachrichtigung: …“ mit „ändern …“ (A6-2) ist keine Angabe des Schnappschusses und
    blockiert den Start nie; „ändern …“ meldet nur das Signal ``benachrichtigung_aendern``.

    Signale
    -------
    benachrichtigung_aendern()
        „ändern …“ wurde gedrückt; das Hauptfenster öffnet den Dialog „Benachrichtigung“.
    """

    benachrichtigung_aendern = Signal()

    def __init__(
        self,
        vorschau: Sequence[StartVorschau],
        geraet: GeraeteStand | None = None,
        parent: QWidget | None = None,
        *,
        benachrichtigung_text: str = "",
        prozess_warnung: str | None = None,
        konfig_max_v: float | None = None,
    ) -> None:
        super().__init__(parent)
        self._vorschau = tuple(vorschau)
        self._konfig_max_v = konfig_max_v
        self.setObjectName("dialog_durchgang_starten")
        self.setWindowTitle("Durchgang starten: echte Messung")
        self.setModal(True)
        self.resize(START_BREITE_PX, START_HOEHE_PX)
        layout = QVBoxLayout(self)
        layout.addWidget(_titel("Durchgang starten: echte Messung"))
        anzahl = QLabel(start_anzahl_text(vorschau))
        anzahl.setObjectName("start_anzahl")
        anzahl.setWordWrap(True)
        layout.addWidget(anzahl)
        spalten = ["Nr", "Einstellungsdatei", "Zieldatei", "Messpunkte", "Generator"]
        tabelle = QTableWidget(len(vorschau), len(spalten))
        tabelle.setObjectName("start_tabelle")
        tabelle.setHorizontalHeaderLabels(spalten)
        kopf_nr = tabelle.horizontalHeaderItem(0)
        if kopf_nr is not None:
            kopf_nr.setToolTip(TOOLTIP_NR_SPALTE)
        tabelle.verticalHeader().setVisible(False)
        tabelle.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        kopf = tabelle.horizontalHeader()
        for nr, modus in enumerate(
            (
                QHeaderView.ResizeMode.ResizeToContents,
                QHeaderView.ResizeMode.Stretch,
                QHeaderView.ResizeMode.Stretch,
                QHeaderView.ResizeMode.ResizeToContents,
                QHeaderView.ResizeMode.ResizeToContents,
            )
        ):
            kopf.setSectionResizeMode(nr, modus)
        tabelle.setWordWrap(True)
        tabelle.setTextElideMode(Qt.TextElideMode.ElideNone)
        for r, v in enumerate(vorschau):
            for spalte, wert in enumerate(start_zeile(v)):
                item = QTableWidgetItem(wert)
                item.setToolTip(start_tooltip(v, spalte))
                tabelle.setItem(r, spalte, item)
        tabelle.resizeRowsToContents()
        self.tabelle = tabelle
        layout.addWidget(tabelle, 1)
        generator = QLabel(geraet_generator_text(geraet, startdialog=True))
        generator.setObjectName("start_generator")
        generator.setWordWrap(True)
        layout.addWidget(generator)
        warnung = QLabel(generator_warnung(vorschau) or "")
        warnung.setObjectName("start_generator_warnung")
        warnung.setProperty("art", "fehler")
        warnung.setWordWrap(True)
        warnung.setVisible(bool(warnung.text()))
        self.warnung = warnung
        layout.addWidget(warnung)
        self._baue_grenze(layout)
        # R-002 (B3a): Warnung bei mehreren PSV-Prozessen bzw. nicht lesbarer Prozessliste; sie
        # blockiert den Start nie.
        prozess = QLabel(f"{t.symbol('warnung')} {prozess_warnung}" if prozess_warnung else "")
        prozess.setObjectName("start_prozesswarnung")
        prozess.setProperty("art", "warn")
        prozess.setWordWrap(True)
        prozess.setVisible(bool(prozess_warnung))
        self.prozess_warnung = prozess
        layout.addWidget(prozess)
        ben_zeile = QHBoxLayout()
        self.lbl_benachrichtigung = QLabel(benachrichtigung_text)
        self.lbl_benachrichtigung.setObjectName("start_benachrichtigung")
        self.lbl_benachrichtigung.setWordWrap(True)
        self.btn_benachrichtigung = QPushButton("ändern …")
        self.btn_benachrichtigung.setObjectName("btn_start_benachrichtigung")
        self.btn_benachrichtigung.setAutoDefault(False)
        self.btn_benachrichtigung.setAccessibleName("Benachrichtigung ändern")
        self.btn_benachrichtigung.clicked.connect(self.benachrichtigung_aendern.emit)
        ben_zeile.addWidget(self.lbl_benachrichtigung, 1)
        ben_zeile.addWidget(self.btn_benachrichtigung)
        layout.addLayout(ben_zeile)
        eingabe_label = QLabel(f"Zur Bestätigung {BESTAETIGUNGSWORT} eintippen")
        self.eingabe = QLineEdit()
        self.eingabe.setObjectName("eingabe_messen")
        eingabe_label.setBuddy(self.eingabe)
        layout.addWidget(eingabe_label)
        layout.addWidget(self.eingabe)
        knoepfe = QDialogButtonBox()
        self.btn_abbrechen = knoepfe.addButton("Abbrechen", QDialogButtonBox.ButtonRole.RejectRole)
        self.btn_abbrechen.setObjectName("btn_start_abbrechen")
        self.btn_starten = knoepfe.addButton(
            "Messung starten", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.btn_starten.setObjectName("btn_messung_starten")
        self.btn_starten.setAutoDefault(False)
        self.btn_starten.setEnabled(False)
        self.btn_abbrechen.setDefault(True)
        knoepfe.accepted.connect(self._annehmen)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)
        self.eingabe.textChanged.connect(self._pruefe)
        self.ed_grenze.textChanged.connect(self._pruefe)
        self._pruefe()
        self.btn_abbrechen.setFocus()

    def _baue_grenze(self, layout: QVBoxLayout) -> None:
        """Feld „Amplitudengrenze (V)“ mit Erklärung und Meldung (verborgen bei Generator aus)."""
        hinweis = grenze_hinweis(self._vorschau, self._konfig_max_v)
        self._grenze_noetig = hinweis is not None
        self.ed_grenze = QLineEdit()
        self.ed_grenze.setObjectName("start_grenze")
        self.ed_grenze.setAccessibleName("Amplitudengrenze der Anregung in V")
        self.ed_grenze.setAccessibleDescription(hinweis or "")
        self.ed_grenze.setFixedWidth(self.fontMetrics().horizontalAdvance("00000000") + 16)
        beschriftung = QLabel("Amplitudengrenze (V)")
        beschriftung.setBuddy(self.ed_grenze)
        self.lbl_grenze_meldung = QLabel()
        self.lbl_grenze_meldung.setObjectName("start_grenze_meldung")
        self.lbl_grenze_meldung.setProperty("art", "fehler")
        self.lbl_grenze_meldung.setWordWrap(True)
        zeile = QHBoxLayout()
        zeile.setContentsMargins(0, 0, 0, 0)
        zeile.addWidget(beschriftung)
        zeile.addWidget(self.ed_grenze)
        zeile.addWidget(self.lbl_grenze_meldung, 1)
        erklaerung = QLabel(hinweis or "")
        erklaerung.setObjectName("start_grenze_hinweis")
        erklaerung.setProperty("art", "gedaempft")
        erklaerung.setWordWrap(True)
        self.grenze_block = QWidget()
        self.grenze_block.setObjectName("start_grenze_block")
        block = QVBoxLayout(self.grenze_block)
        block.setContentsMargins(0, 0, 0, 0)
        block.addLayout(zeile)
        block.addWidget(erklaerung)
        self.grenze_block.setVisible(self._grenze_noetig)
        if self._grenze_noetig:
            self.resize(START_BREITE_PX, START_HOEHE_MIT_GRENZE_PX)
        layout.addWidget(self.grenze_block)

    def _bewerte_grenze(self) -> tuple[float | None, str]:
        """Eingegebene Grenze in V (``None``: keine) und Grund der Sperre („“: kein Grund)."""
        text = self.ed_grenze.text()
        if not self._grenze_noetig:
            return None, ""
        grenze: float | None = None
        if text.strip():
            grenze, grund = grenze_aus_eingabe(text)
            if grund:
                return None, grund
        return grenze, start_anregung_problem(self._vorschau, grenze, self._konfig_max_v) or ""

    def amplitudengrenze_v(self) -> float | None:
        """Eingegebene Amplitudengrenze in V; ``None``: keine Anregung vorgesehen."""
        return self._bewerte_grenze()[0]

    def setze_benachrichtigung_text(self, text: str) -> None:
        """Aktualisiert die Zeile „Benachrichtigung: …“ (folgt der Wahl sofort)."""
        if self.lbl_benachrichtigung.text() != text:
            self.lbl_benachrichtigung.setText(text)

    def _startklar(self) -> bool:
        return self.eingabe.text() == BESTAETIGUNGSWORT and not self._bewerte_grenze()[1]

    def _pruefe(self, _text: str = "") -> None:
        self.lbl_grenze_meldung.setText(self._bewerte_grenze()[1])
        self.btn_starten.setEnabled(self._startklar())

    def _annehmen(self) -> None:
        if self._startklar():
            self.accept()


class GeraetDialog(QDialog):
    """Dialog 3.10 „Gerät“: schreibgeschützte Anzeige aus dem Zustandsbild."""

    def __init__(
        self,
        info: GeraeteInfo | None,
        parent: QWidget | None = None,
        *,
        stand: GeraeteStand | None = None,
        diagnose: GeraeteDiagnose | None = None,
        konfiguration: Mapping[str, object] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("dialog_geraet")
        self.setWindowTitle("Gerät")
        layout = QVBoxLayout(self)
        layout.addWidget(_titel("Gerät"))
        if info is None:
            nicht = QLabel("Nicht verbunden.")
            nicht.setObjectName("geraet_nicht_verbunden")
            layout.addWidget(nicht)
        else:
            form = QFormLayout()
            hardware = "\n".join(f"{k}: {v}" for k, v in sorted(info.hardware.items())) or "–"
            for name, wert, objekt in (
                ("PSV-Version", info.psv_version, "geraet_version"),
                (
                    "Modus",
                    "Erfassung (Acquisition)" if info.erfassungsmodus else "nicht Erfassung",
                    "geraet_modus",
                ),
                ("Gerätezustand (State)", info.zustand.value, "geraet_state"),
                (
                    "Meldungen unterdrückt",
                    "ja" if info.meldungen_unterdrueckt else "nein",
                    "geraet_suppress",
                ),
                ("Hardware", hardware, "geraet_hardware"),
                ("Lademaske", info.lademaske or "–", "geraet_lademaske"),
                ("Messpunkte", messpunkte_text(stand), "geraet_messpunkte"),
                ("Generator", geraet_generator_text(stand), "geraet_generator"),
                ("Aufrufprotokoll", diagnose_text(diagnose), "geraet_aufrufe"),
                ("Konfiguration", konfiguration_text(konfiguration), "geraet_konfiguration"),
            ):
                label = QLabel(wert)
                label.setObjectName(objekt)
                label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                label.setWordWrap(True)
                form.addRow(name, label)
            layout.addLayout(form)
        knoepfe = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        schliessen = knoepfe.button(QDialogButtonBox.StandardButton.Close)
        schliessen.setText("Schließen")
        schliessen.setObjectName("btn_geraet_schliessen")
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)


Uebernahme = Callable[[Path, float], tuple[str | None, str | None]]
"""Setzt Ordner und Standard-Zeitlimit (s) in der Sitzung; liefert je Feld Fehlertext/None."""


class EinstellungenDialog(QDialog):
    """Dialog 3.11 „Einstellungen“: Messdaten-Ordner und Standard-Zeitlimit.

    Parameters
    ----------
    ordner : str or None
        Aktueller Messdaten-Ordner.
    zeitlimit_s : float
        Aktuelles Standard-Zeitlimit der Sitzung in s.
    uebernehmen : callable
        Setzt Ordner und Zeitlimit in der Sitzung; gibt ``(fehler_ordner, fehler_limit)``
        zurück (je ``None`` bei Erfolg). Die Prüfung des Ordners macht die Sitzung.
    probleme : sequence of str
        Meldungen der Sitzung zum aktuellen Ordner; sie stehen beim Öffnen unter dem Feld.
    """

    def __init__(
        self,
        ordner: str | None,
        zeitlimit_s: float,
        uebernehmen: Uebernahme,
        parent: QWidget | None = None,
        *,
        probleme: Sequence[str] = (),
    ) -> None:
        super().__init__(parent)
        self.setObjectName("dialog_einstellungen")
        self.setWindowTitle("Einstellungen")
        self.setMinimumWidth(EINSTELLUNGEN_MIN_BREITE_PX)
        self._uebernehmen = uebernehmen
        self.ordner_waehlen: Callable[[str], str | None] = self._ordner_dialog
        layout = QVBoxLayout(self)
        layout.addWidget(_titel("Einstellungen"))
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.ordner = QLineEdit(ordner or "")
        self.ordner.setObjectName("einstellung_ordner")
        self.ordner.setFont(schrift(t.SCHRIFT_PT_MONO, mono=True))
        waehlen = QPushButton("Wählen …")
        waehlen.setObjectName("btn_ordner_waehlen")
        waehlen.clicked.connect(self._waehle)
        zeile = QWidget()
        zeile_layout = QHBoxLayout(zeile)
        zeile_layout.setContentsMargins(0, 0, 0, 0)
        zeile_layout.addWidget(self.ordner, 1)
        zeile_layout.addWidget(waehlen)
        self.fehler = QLabel()
        self.fehler.setObjectName("einstellung_ordner_fehler")
        self.fehler.setProperty("art", "fehler")
        self.fehler.setWordWrap(True)
        self.fehler.hide()
        behaelter = QWidget()
        b_layout = QVBoxLayout(behaelter)
        b_layout.setContentsMargins(0, 0, 0, 0)
        b_layout.addWidget(zeile)
        b_layout.addWidget(self.fehler)
        label_ordner = QLabel("&Messdaten-Ordner")
        label_ordner.setBuddy(self.ordner)
        form.addRow(label_ordner, behaelter)
        self.limit = QSpinBox()
        self.limit.setObjectName("einstellung_limit")
        self.limit.setRange(1, LIMIT_MAX_S)
        self.limit.setValue(self._ganz(zeitlimit_s))
        self._limit_geladen_s = zeitlimit_s
        self.limit.setSuffix(" s")
        tipp = "Gilt für Messungen ohne eigenes Limit, ab dem nächsten Durchgang."
        if zeitlimit_s != float(self.limit.value()):  # das Feld zeigt nur ganze Sekunden
            tipp += (
                f" Der eingestellte Wert {zeitlimit_s:g} s".replace(".", ",")
                + " bleibt erhalten, solange das Feld nicht geändert wird."
            )
        self.limit.setToolTip(tipp)
        self.limit_fehler = QLabel()
        self.limit_fehler.setObjectName("einstellung_limit_fehler")
        self.limit_fehler.setProperty("art", "fehler")
        self.limit_fehler.setWordWrap(True)
        self.limit_fehler.hide()
        limit_behaelter = QWidget()
        l_layout = QVBoxLayout(limit_behaelter)
        l_layout.setContentsMargins(0, 0, 0, 0)
        l_layout.addWidget(self.limit)
        l_layout.addWidget(self.limit_fehler)
        label_limit = QLabel("Standard-&Zeitlimit")
        label_limit.setBuddy(self.limit)
        form.addRow(label_limit, limit_behaelter)
        layout.addLayout(form)
        knoepfe = QDialogButtonBox()
        abbrechen = knoepfe.addButton("Abbrechen", QDialogButtonBox.ButtonRole.RejectRole)
        abbrechen.setObjectName("btn_einstellungen_abbrechen")
        self.btn_uebernehmen = knoepfe.addButton(
            "Übernehmen", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.btn_uebernehmen.setObjectName("btn_einstellungen_uebernehmen")
        knoepfe.accepted.connect(self._annehmen)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)
        if probleme:
            self._zeige_fehler(f"{t.symbol('fehler')} " + "; ".join(probleme))

    @staticmethod
    def _ganz(limit_s: float) -> int:
        return min(max(round(limit_s), 1), LIMIT_MAX_S)

    def _limit_s(self) -> float:
        """Standard-Zeitlimit in s; ein nicht ganzzahliger Wert bleibt, solange das Feld stimmt."""
        if self.limit.value() == self._ganz(self._limit_geladen_s):
            return self._limit_geladen_s
        return float(self.limit.value())

    def _waehle(self) -> None:
        pfad = self.ordner_waehlen(self.ordner.text())
        if pfad:
            self.ordner.setText(pfad)

    def _ordner_dialog(self, start: str) -> str | None:  # pragma: no cover - modaler Dialog
        pfad = QFileDialog.getExistingDirectory(self, "Messdaten-Ordner wählen", start)
        return pfad or None

    def _annehmen(self) -> None:
        text = self.ordner.text().strip()
        self.fehler.hide()
        self.limit_fehler.hide()
        if not text:
            self._zeige_fehler(f"{t.symbol('fehler')} Bitte einen Ordner angeben.")
            return
        fehler_ordner, fehler_limit = self._uebernehmen(Path(text), self._limit_s())
        if fehler_ordner:
            self._zeige_fehler(f"{t.symbol('fehler')} {fehler_ordner}")
        if fehler_limit:
            self.limit_fehler.setText(f"{t.symbol('fehler')} {fehler_limit}")
            self.limit_fehler.show()
        if fehler_ordner or fehler_limit:
            return
        self.accept()

    def _zeige_fehler(self, text: str) -> None:
        self.fehler.setText(text)
        self.fehler.show()
