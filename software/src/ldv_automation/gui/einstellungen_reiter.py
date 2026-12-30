"""Hauptreiter „Einstellungen“ (R-090/R-091, PL-090 M6, Brief UI-K1, Kriterien UI-1 bis UI-17).

Aufbau von oben nach unten: Hinweisband, Kopfleiste (Quelle, Laden, Zurücklesen, Speichern,
Übernehmen, Stand), Arbeitsfläche (Reiterliste 160 px links, Formularfläche rechts). Die
Anregungsleiste (M10, :class:`~.anregungsleiste.Anregungsleiste`) steht fest in
:attr:`EinstellungenSeite.unten`, ohne mitzuscrollen.

Die Seite schreibt nie direkt: „Einstellungen übernehmen“ ruft nur
``Sitzung.setze_geraete_einstellungen`` (M4); Lesen, ``.set`` laden und speichern laufen über
das optionale Protokoll :class:`~.fassade.EinstellungenLeser`. Fehlt es, zeigt die Seite
„Noch nicht gelesen“ und sperrt die betroffenen Knöpfe mit Grund.
"""

from __future__ import annotations

import itertools
from collections.abc import Collection
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG, EinstellungsSpec, Reiter
from ldv_automation.gui import tokens as t
from ldv_automation.gui.anregungsleiste import Anregungsleiste
from ldv_automation.gui.anzeige import Hinweis
from ldv_automation.gui.dialoge import frage
from ldv_automation.gui.einstellungen_felder import (
    AnzeigeFeld,
    FeldKopf,
    FeldZeile,
    KanalTabelle,
)
from ldv_automation.gui.einstellungen_modell import (
    FELD_SIGNALFORM,
    REITER_NAMEN,
    SIGNALFORM_PSEUDO_RANDOM,
    TABELLEN,
    TEXT_GENERATOR_HINWEIS,
    TEXT_UNGELESEN,
    EinstellungenModell,
    ErgebnisBild,
    Gesamtsperre,
    LesungBild,
    formular_eintraege,
    gesamtsperre,
    hinweis_ergebnis,
    hinweis_lesefehler,
    hinweis_quelle_neu,
    hinweis_sperre,
)
from ldv_automation.gui.fassade import EinstellungenKern, EinstellungenLeser
from ldv_automation.gui.hinweisband import Hinweisband
from ldv_automation.gui.stil import setze_eigenschaft
from ldv_automation.sitzung import SpeichernAmGeraetGescheitert, Zustandsbild

BREITE_REITERLISTE_PX = 160
GRUPPEN_TITEL = {
    "allgemein": "Messung",
    "mittelung": "Mittelung",
    "fft": "Frequenz",
    "trigger": "Trigger",
    "se": "Signalverbesserung (SE)",
    "vibrometer": "Vibrometer",
    "generator": "Generator",
    "hardware": "Hardware",
}
GRUND_KEIN_LESER = "Zurücklesen ist mit dieser Sitzung noch nicht möglich"
DATEIFILTER_SET = "PSV-Einstellungen (*.set)"
OHNE_PFAD = "(keine Datei gewählt)"


class _ReiterFlaeche(QScrollArea):
    """Formularfläche eines Reiters (vertikal scrollend) mit Feldzeilen und Tabelle."""

    def __init__(self, name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.name = name
        self.setObjectName(f"flaeche_{name}")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.zeilen: dict[str, FeldZeile] = {}
        self.tabelle: KanalTabelle | None = None
        self.kennung: object = None
        self.hinweis_label: QLabel | None = None
        self.leer_label: QLabel | None = None


class EinstellungenSeite(QWidget):
    """Inhalt des Hauptreiters „Einstellungen“.

    Parameters
    ----------
    sitzung : EinstellungenKern
        Sitzung (M4-API). Unterstützt sie zusätzlich :class:`EinstellungenLeser`, sind
        Zurücklesen, ``.set`` laden und speichern bedienbar.
    editor_schluessel : collection of str
        Schlüssel, die der ``Editor`` besitzt (nur lesbar, Brief „Verhältnis zum Editor“).
    """

    def __init__(
        self,
        sitzung: EinstellungenKern,
        *,
        editor_schluessel: Collection[str] = (),
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("einstellungen")
        self._sitzung = sitzung
        self._leser: EinstellungenLeser | None = (
            sitzung if isinstance(sitzung, EinstellungenLeser) else None
        )
        self.modell = EinstellungenModell(editor_schluessel=editor_schluessel)
        self._sperre: Gesamtsperre | None = None
        self._meldung: Hinweis | None = None
        self._busy: str | None = None
        self._schreiben_nr: int | None = None
        self._lesen_nr: int | None = None
        self._lesen_aus_set = False
        self._lesen_nach_schreiben = False
        self._quelle_set = True
        self._bild: Zustandsbild = sitzung.zustandsbild()
        self._verbindung_kennung: tuple[object, object] = self._kennung_verbindung(self._bild)
        self._dialog_zurueckgelesen = False
        self._psv_zuletzt = False
        self._intern = False
        self._baue()
        self.aktualisiere(self._bild)

    # --- Aufbau ---------------------------------------------------------------------------------

    def _baue(self) -> None:
        haupt = QVBoxLayout(self)
        haupt.setContentsMargins(0, 0, 0, 0)
        haupt.setSpacing(0)
        self.hinweisband = Hinweisband()
        self.hinweisband.setObjectName("einstellungen_hinweisband")
        self.hinweisband.knopf_geklickt.connect(self._band_knopf)
        haupt.addWidget(self.hinweisband)
        haupt.addWidget(self._baue_kopf())

        arbeit = QWidget()
        zeile = QHBoxLayout(arbeit)
        zeile.setContentsMargins(0, 0, 0, 0)
        zeile.setSpacing(0)
        self.liste = QListWidget()
        self.liste.setObjectName("reiterliste")
        self.liste.setAccessibleName("Einstellungsreiter")
        self.liste.setFixedWidth(BREITE_REITERLISTE_PX)
        for name in REITER_NAMEN:
            self.liste.addItem(QListWidgetItem(name))
        self.liste.currentRowChanged.connect(self._reiter_gewaehlt)
        zeile.addWidget(self.liste)
        self.stapel = QStackedWidget()
        self.flaechen: list[_ReiterFlaeche] = []
        for name in REITER_NAMEN:
            fl = _ReiterFlaeche(name)
            self.flaechen.append(fl)
            self.stapel.addWidget(fl)
        zeile.addWidget(self.stapel, 1)
        haupt.addWidget(arbeit, 1)
        # Platz für die Anregungsleiste (M10): fest unten, scrollt nicht mit.
        self.unten = QVBoxLayout()
        self.unten.setContentsMargins(0, 0, 0, 0)
        haupt.addLayout(self.unten)
        self.leiste = Anregungsleiste(self._sitzung)
        self.leiste.zum_generator.connect(
            lambda: self.liste.setCurrentRow(REITER_NAMEN.index("Generator"))
        )
        self.leiste.zustand_geaendert.connect(self._zeige)
        self.unten.addWidget(self.leiste)

        self.setTabOrder(self.btn_uebernehmen, self.liste)
        self.liste.setCurrentRow(0)
        for i in range(len(REITER_NAMEN)):
            kuerzel = QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self)
            kuerzel.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            kuerzel.activated.connect(lambda i=i: self.liste.setCurrentRow(i))
        uebernehmen = QShortcut(QKeySequence("Ctrl+Return"), self)
        uebernehmen.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        uebernehmen.activated.connect(self._uebernehmen_taste)
        uebernehmen2 = QShortcut(QKeySequence("Ctrl+Enter"), self)
        uebernehmen2.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        uebernehmen2.activated.connect(self._uebernehmen_taste)

    def _baue_kopf(self) -> QWidget:
        kopf = QFrame()
        kopf.setObjectName("quelleleiste")
        kopf.setStyleSheet(f"QFrame#quelleleiste {{ background: {t.C_LEISTE}; }}")
        raster = QGridLayout(kopf)
        raster.setContentsMargins(t.FENSTERRAND_PX, 4, t.FENSTERRAND_PX, 4)
        raster.setHorizontalSpacing(8)
        raster.addWidget(QLabel("Quelle:"), 0, 0)
        self.rb_set = QRadioButton(".set laden")
        self.rb_set.setObjectName("rb_quelle_set")
        self.rb_neu = QRadioButton("komplett neu")
        self.rb_neu.setObjectName("rb_quelle_neu")
        self.rb_set.setChecked(True)
        self.rb_set.toggled.connect(self._quelle_gewechselt)
        self.pfad = QLineEdit()
        self.pfad.setObjectName("set_pfad")
        self.pfad.setReadOnly(True)
        self.pfad.setPlaceholderText(OHNE_PFAD)
        self.pfad.setAccessibleName("Pfad der .set-Datei")
        self.btn_durchsuchen = QPushButton("Durchsuchen …")
        self.btn_durchsuchen.setObjectName("btn_set_durchsuchen")
        self.btn_laden = QPushButton("Laden")
        self.btn_laden.setObjectName("btn_set_laden")
        self.btn_lesen = QPushButton("Aus PSV zurücklesen")
        self.btn_lesen.setObjectName("btn_zuruecklesen")
        self.btn_speichern = QPushButton("Als .set speichern")
        self.btn_speichern.setObjectName("btn_set_speichern")
        self.btn_uebernehmen = QPushButton("Einstellungen übernehmen")
        self.btn_uebernehmen.setObjectName("btn_einstellungen_uebernehmen")
        self.btn_uebernehmen.setProperty("art", "primaer_gefuellt")
        self.lbl_stand = QLabel()
        self.lbl_stand.setObjectName("lbl_stand")
        self.lbl_stand.setAccessibleName("Stand der Einstellungen")
        self.lbl_set_zaehler = QLabel()
        self.lbl_set_zaehler.setObjectName("lbl_set_zaehler")
        self.lbl_grund = QLabel()
        self.lbl_grund.setObjectName("lbl_grund_gesperrt")
        self.lbl_grund.setProperty("art", "gedaempft")
        self.lbl_grund.setWordWrap(True)
        zeile1 = QHBoxLayout()
        for w in (self.rb_set, self.rb_neu):
            zeile1.addWidget(w)
        zeile1.addWidget(self.pfad, 1)
        zeile1.addWidget(self.btn_durchsuchen)
        zeile1.addWidget(self.btn_laden)
        raster.addLayout(zeile1, 0, 1)
        zeile2 = QHBoxLayout()
        zeile2.addWidget(self.btn_lesen)
        zeile2.addWidget(self.btn_speichern)
        zeile2.addWidget(self.btn_uebernehmen)
        zeile2.addWidget(self.lbl_grund, 1)
        zeile2.addWidget(self.lbl_stand)
        zeile2.addWidget(self.lbl_set_zaehler)
        raster.addLayout(zeile2, 1, 0, 1, 2)
        self.btn_durchsuchen.clicked.connect(self._durchsuchen)
        self.btn_laden.clicked.connect(self._laden)
        self.btn_lesen.clicked.connect(self._lesen)
        self.btn_speichern.clicked.connect(self._speichern)
        self.btn_uebernehmen.clicked.connect(self._uebernehmen)
        for b in (self.btn_durchsuchen, self.btn_laden, self.btn_lesen, self.btn_speichern):
            b.setAutoDefault(False)
        self.setTabOrder(self.rb_set, self.pfad)
        self.setTabOrder(self.pfad, self.btn_durchsuchen)
        self.setTabOrder(self.btn_durchsuchen, self.btn_laden)
        self.setTabOrder(self.btn_laden, self.btn_lesen)
        self.setTabOrder(self.btn_lesen, self.btn_speichern)
        self.setTabOrder(self.btn_speichern, self.btn_uebernehmen)
        return kopf

    # --- Reiterinhalt ------------------------------------------------------------------------

    def _kennung(self, name: str) -> object:
        signalform = self.modell.feld(FELD_SIGNALFORM).ist if name == "Generator" else None
        return (self.modell.kanal_anzahl(), signalform)

    def _reiter_gewaehlt(self, zeile: int) -> None:
        if zeile < 0:
            return
        self.stapel.setCurrentIndex(zeile)
        self._baue_flaeche(zeile)
        self._ordne_tab()
        self._zeige()

    def _ordne_tab(self) -> None:
        """Tab-Reihenfolge: Reiterliste, Felder der Fläche, dann die Anregungsleiste (Brief)."""
        inhalt = self.flaechen[self.stapel.currentIndex()].widget()
        if inhalt is None:
            return
        felder = [
            w
            for w in inhalt.findChildren(QWidget)
            if w.focusPolicy() != Qt.FocusPolicy.NoFocus
            and w.focusProxy() is None
            and w.window() is self.window()  # nicht die Aufklapplisten (eigene Fenster)
        ]
        kette = [self.liste, *felder, *self.leiste.fokuskette()]
        for a, b in itertools.pairwise(kette):
            QWidget.setTabOrder(a, b)

    def _baue_flaeche(self, i: int) -> None:
        """Baut die Fläche des Reiters ``i`` neu, wenn Kanalzahl oder Signalform sich änderten."""
        fl = self.flaechen[i]
        name = REITER_NAMEN[i]
        kennung = self._kennung(name)
        if fl.kennung == kennung and fl.widget() is not None:
            return
        fl.kennung = kennung
        inhalt = QWidget()
        spalte = QVBoxLayout(inhalt)
        spalte.setContentsMargins(t.FENSTERRAND_PX, t.FENSTERRAND_PX, t.FENSTERRAND_PX, 8)
        fl.zeilen = {}
        fl.tabelle = None
        reiter: Reiter = name  # type: ignore[assignment]
        signalform = kennung[1] if isinstance(kennung, tuple) else None
        if reiter in TABELLEN:
            tabelle = KanalTabelle(name, TABELLEN[reiter])
            tabelle.eingabe_geaendert.connect(self._eingabe)
            tabelle.setze_kanaele(self.modell.kanal_anzahl())
            fl.tabelle = tabelle
            fl.leer_label = QLabel(TEXT_UNGELESEN)
            fl.leer_label.setObjectName("tabelle_leer")
        gruppen: dict[str, list[EinstellungsSpec]] = {}
        for spec in formular_eintraege(
            reiter, EINSTELLUNGSKATALOG, signalform if isinstance(signalform, str) else None
        ):
            gruppen.setdefault(spec.schluessel.split(".")[0], []).append(spec)
        if fl.tabelle is not None and reiter != "SE":
            spalte.addWidget(self._gruppe(name, [x for x in (fl.leer_label, fl.tabelle) if x]))
        for prefix, specs in gruppen.items():
            titel = GRUPPEN_TITEL.get(prefix, prefix)
            zeilen: list[QWidget] = [FeldKopf()]
            for spec in specs:
                z: FeldZeile = (
                    AnzeigeFeld(spec.schluessel, spec)
                    if spec.schreibbarkeit == "nur_lesen"
                    else FeldZeile(spec.schluessel, spec)
                )
                z.eingabe_geaendert.connect(self._eingabe)
                fl.zeilen[spec.schluessel] = z
                zeilen.append(z)
            spalte.addWidget(self._gruppe(titel, zeilen))
        if fl.tabelle is not None and reiter == "SE":
            spalte.addWidget(self._gruppe("Kanäle", [x for x in (fl.leer_label, fl.tabelle) if x]))
        if reiter == "Generator" and (signalform in (None, SIGNALFORM_PSEUDO_RANDOM)):
            hinweis = QLabel(TEXT_GENERATOR_HINWEIS)
            hinweis.setObjectName("generator_hinweis")
            hinweis.setProperty("art", "gedaempft")
            spalte.addWidget(hinweis)
            fl.hinweis_label = hinweis
        spalte.addStretch(1)
        fl.setWidget(inhalt)
        inhalt.updateGeometry()
        if i == self.stapel.currentIndex():
            self._ordne_tab()  # neue Felder stünden sonst am Ende der Tab-Kette

    @staticmethod
    def _gruppe(titel: str, inhalt: list[QWidget]) -> QFrame:
        rahmen = QFrame()
        # objectName nur aus ASCII-Buchstaben/Ziffern, sonst ist der QSS-Selektor ungültig.
        name = "".join(c if c.isascii() and c.isalnum() else "_" for c in titel)
        rahmen.setObjectName(f"gruppe_{name}")
        rahmen.setStyleSheet(f"QFrame#gruppe_{name} {{ border: 1px solid {t.C_LINIE}; }}")
        lay = QVBoxLayout(rahmen)
        lay.setContentsMargins(8, 4, 8, 4)
        kopf = QLabel(titel)
        kopf.setStyleSheet("font-weight: bold; border: none;")
        lay.addWidget(kopf)
        for w in inhalt:
            lay.addWidget(w)
        return rahmen

    # --- Eingaben und Aktionen --------------------------------------------------------------

    def _eingabe(self, schluessel: str, wert: object) -> None:
        if self._intern or self._sperre is not None or self._busy:
            self._zeige()
            return
        self.modell.setze_eingabe(schluessel, wert)
        self._meldung = None if not self.modell.anzahl_aenderungen() else self._meldung
        self._zeige()

    def _uebernehmen_taste(self) -> None:
        if self.btn_uebernehmen.isEnabled():
            self._uebernehmen()

    def _uebernehmen(self) -> None:
        soll = self.modell.aenderungen()
        if not soll or self._sperre is not None or self._busy:
            return
        try:
            nr = self._sitzung.setze_geraete_einstellungen(soll)
        except ValueError as fehler:
            self._meldung = Hinweis(
                "E3", f"{t.symbol('fehler')} Nichts geschrieben: {fehler}", "fehler"
            )
            self._zeige()
            return
        self._schreiben_nr = nr
        self._busy = f"Schreibe … ({len(soll)} Felder)"
        self._meldung = None
        self._zeige()

    def _lesen(self) -> None:
        if self._leser is None or self._busy:
            return
        try:
            nr = self._leser.lies_geraete_einstellungen()
        except ValueError as fehler:
            self.modell.markiere_lesefehler()
            self._meldung = hinweis_lesefehler(str(fehler))
            self._zeige()
            return
        self._starte_lesen(nr, aus_set=False, nach_schreiben=False)

    def _starte_lesen(self, nr: int, *, aus_set: bool, nach_schreiben: bool) -> None:
        self._lesen_nr = nr
        self._lesen_aus_set = aus_set
        self._lesen_nach_schreiben = nach_schreiben
        self._busy = "Lese … (Einstellungen aus PSV)"
        self._meldung = None
        self._zeige()

    def _frage_verwerfen(self) -> bool:
        """Fragt „Änderungen verwerfen?“; ``True`` bei „Verwerfen“ (Tests ersetzen die Methode)."""
        n = self.modell.anzahl_aenderungen()
        box, ja = frage(  # pragma: no cover - modaler Dialog
            self,
            "Änderungen verwerfen?",
            f"{n} Änderung(en) sind noch nicht in PSV übernommen.",
            "Verwerfen",
            "Abbrechen",
            ja_gefahr=True,
            symbol=QMessageBox.Icon.Warning,
        )
        box.exec()  # pragma: no cover
        return box.clickedButton() is ja  # pragma: no cover

    def _verwerfen_bestaetigt(self) -> bool:
        if not self.modell.anzahl_aenderungen():
            return True
        if not self._frage_verwerfen():
            return False
        self.modell.verwirf_aenderungen()
        return True

    def _quelle_gewechselt(self, set_gewaehlt: bool) -> None:
        if self._intern:
            return
        if not self._verwerfen_bestaetigt():
            self._intern = True
            try:
                self.rb_set.setChecked(not set_gewaehlt)
                self.rb_neu.setChecked(set_gewaehlt)
            finally:
                self._intern = False
            return
        self._quelle_set = set_gewaehlt
        if set_gewaehlt:
            self._meldung = None
        else:
            self.modell.vergiss_set()
            self._meldung = None
            if self._leser is not None and self._sperre is None:
                self._lesen()
        self._zeige()

    def _durchsuchen(self) -> None:
        pfad = self._pfad_waehlen()
        if pfad:
            self.pfad.setText(pfad)
            self._zeige()

    def _pfad_waehlen(self) -> str | None:  # pragma: no cover - modaler Dateidialog
        pfad, _filter = QFileDialog.getOpenFileName(
            self, "PSV-Einstellungen laden", "", DATEIFILTER_SET
        )
        return pfad or None

    def _pfad_speichern(self) -> str | None:  # pragma: no cover - modaler Dateidialog
        pfad, _filter = QFileDialog.getSaveFileName(
            self, "PSV-Einstellungen speichern", "", DATEIFILTER_SET
        )
        return pfad or None

    def _laden(self) -> None:
        text = self.pfad.text().strip()
        if self._leser is None or not text or self._busy:
            return
        if not self._verwerfen_bestaetigt():
            return
        try:
            nr = self._leser.lade_set_datei(Path(text))
        except ValueError as fehler:
            self._meldung = hinweis_lesefehler(str(fehler))
            self._zeige()
            return
        self._starte_lesen(nr, aus_set=True, nach_schreiben=False)

    def _speichern(self) -> None:
        if self._leser is None or self._busy:
            return
        pfad = self._pfad_speichern()
        if not pfad:
            return
        try:
            self._leser.speichere_set_datei(Path(pfad))
        except ValueError as fehler:
            if isinstance(fehler, SpeichernAmGeraetGescheitert):
                self._dialog_zurueckgelesen = False
            self._meldung = Hinweis(
                "E8", f"{t.symbol('fehler')} Speichern fehlgeschlagen: {fehler}", "fehler"
            )
        else:
            # Der Befehl hat PSV erreicht: ab jetzt gilt der Dialogstand der Sitzung. Eine
            # Ablehnung davor (z. B. Datei existiert) sagt nichts über PSV, der Merker bleibt.
            self._dialog_zurueckgelesen = False
            self._meldung = Hinweis(
                "E9", f"{t.symbol('fertig')} Einstellungen gespeichert: {pfad}", "neutral"
            )
        self._zeige()

    def _band_knopf(self, schluessel: str) -> None:
        if schluessel == "wiederholen":
            self._lesen()
        elif schluessel == "quittieren":
            self.leiste.quittiere()
            self._zeige()

    # --- Aktualisierung --------------------------------------------------------------------------

    def anregung_aktiv(self) -> bool:
        """Gibt ``True`` zurück, wenn eine Anregung läuft oder nicht sicher gestoppt ist (UI-29)."""
        return self.leiste.anregung_aktiv()

    def anregung_status_text(self) -> str:
        """Text für die Statuszeile des Hauptfensters (leer ohne aktive Anregung)."""
        return self.leiste.status_text()

    def stoppe_anregung(self, warte_s: float | None = None) -> bool:
        """Stoppt die Anregung und wartet auf den bestätigten Stopp (Fenster schließen, UI-29)."""
        ok = (
            self.leiste.stoppe_und_warte()
            if warte_s is None
            else self.leiste.stoppe_und_warte(warte_s)
        )
        self._zeige()
        return ok

    def _wert_generator(self, schluessel: str) -> object:
        f = self.modell.felder.get(schluessel)
        return f.ist if f is not None and f.ist_bekannt else None

    def _generator_amplitude(self) -> object:
        """Amplitude aus dem Generator-Feld, sonst aus dem zuletzt gelesenen Gerätestand."""
        wert = self._wert_generator("generator.amplitude_v")
        if wert is None and self._bild.geraete_stand is not None:
            wert = self._bild.geraete_stand.generator.amplitude_v
        return wert

    def _aktualisiere_leiste(self) -> None:
        self.leiste.aktualisiere(
            self._bild,
            amplitude_v=self._generator_amplitude(),
            offset_v=self._wert_generator("generator.offset_v"),
            aenderungen_offen=self.modell.anzahl_aenderungen() > 0,
        )

    @staticmethod
    def _kennung_verbindung(bild: Zustandsbild) -> tuple[object, object]:
        """Verbindung und Betriebsart, zu denen ein gelesener Stand gehört (KORR-GUI #1)."""
        return (bild.verbindung, bild.betriebsart)

    def _pruefe_verbindung(self) -> None:
        """Führt den Stand als „nicht gelesen“, sobald Verbindung oder Betriebsart wechseln.

        Der gelesene Stand gehört zu einem Gerät und einer Betriebsart. Nach Trennen, Neuverbinden
        oder Betriebsartwechsel wäre er ein veralteter „Ist“-Wert; offene Anfragen verfallen.
        """
        kennung = self._kennung_verbindung(self._bild)
        if kennung == self._verbindung_kennung:
            return
        self._verbindung_kennung = kennung
        self.modell.setze_ungelesen()
        self._schreiben_nr = self._lesen_nr = self._busy = None
        self._dialog_zurueckgelesen = False
        self._meldung = None

    def aktualisiere(self, bild: Zustandsbild | None = None) -> None:
        """Holt Ergebnisse ab und zeigt den Stand (vom Hauptfenster im Takt gerufen)."""
        if bild is not None:
            self._bild = bild
        self._pruefe_verbindung()
        self._poll()
        self._zeige()

    def _poll(self) -> None:
        if self._schreiben_nr is not None:
            ergebnis = self._sitzung.einstellungs_ergebnis()
            if ergebnis is not None and ergebnis.anfrage == self._schreiben_nr:
                self._schreiben_nr = None
                self._busy = None
                self._ergebnis(ergebnis)
        if self._lesen_nr is not None and self._leser is not None:
            lesung = self._leser.einstellungs_lesung()
            if lesung is not None and lesung.anfrage == self._lesen_nr:
                self._lesen_nr = None
                self._busy = None
                self._lesung(lesung)

    def _ergebnis(self, ergebnis: ErgebnisBild) -> None:
        if ergebnis.status != "abgelehnt" or ergebnis.gesperrt:
            # PSV wurde erreicht: ab jetzt gilt der Dialogstand der Sitzung (des Schreibens)
            self._dialog_zurueckgelesen = False
        self.modell.wende_ergebnis(ergebnis)
        self._meldung = hinweis_ergebnis(ergebnis)
        if self._leser is not None and ergebnis.status != "abgelehnt":
            try:
                nr = self._leser.lies_geraete_einstellungen()
            except ValueError:
                return
            fehler = self._meldung
            self._starte_lesen(nr, aus_set=False, nach_schreiben=True)
            self._meldung = fehler

    def _lesung(self, lesung: LesungBild) -> None:
        if not lesung.ok:
            self._dialog_zurueckgelesen = False
            self.modell.markiere_lesefehler()
            self._meldung = hinweis_lesefehler(lesung.meldung or "unbekannter Fehler")
            return
        # Nutzerentscheid 2026-12-24 (KORR-GUI #2): ein gelungenes Lesen belegt, dass PSV die
        # Einstellungen wieder freigibt. ANNAHME (am Messrechner zu prüfen, siehe
        # docs/pruefanleitung_skript_messen.md): bei offenem PSV-Dialog scheitert das Lesen; der
        # Simulator liest dagegen auch bei offenem Dialog. Die Sitzung hält ihren „Dialog offen“-
        # Stand bis zum nächsten Schreiben, Laden oder Speichern; die Seite hebt die Sperre bis
        # dahin selbst auf. Nur ein **erfolgreiches** Zurücklesen hebt sie auf (KORR-GUI-2
        # Befund 2): meldet PSV einzelne Felder als gesperrt, bleibt die Sperre bestehen.
        self._dialog_zurueckgelesen = not lesung.gesperrt
        self.modell.uebernimm_lesung(
            lesung, aus_set=self._lesen_aus_set, nach_schreiben=self._lesen_nach_schreiben
        )
        if self._lesen_aus_set:
            self._meldung = None
        for i in range(len(self.flaechen)):
            if i == self.stapel.currentIndex():
                self._baue_flaeche(i)

    def _zeige(self) -> None:
        self._intern = True
        try:
            self._zeige_intern()
        finally:
            self._intern = False

    def _sperre_jetzt(self) -> Gesamtsperre | None:
        psv = self._leser.psv_einstellungsdialog_offen() if self._leser is not None else None
        if psv and not self._psv_zuletzt:
            self._dialog_zurueckgelesen = False  # neuer „Dialog offen“-Stand der Sitzung gilt
        self._psv_zuletzt = bool(psv)
        if self._dialog_zurueckgelesen and psv:
            psv = False
        sperre = gesamtsperre(
            self._bild,
            psv_dialog_offen=psv,
            anregung_laeuft=self.leiste.sperrt_einstellungen(),
        )
        if sperre is None and self._busy:
            return Gesamtsperre("beschaeftigt", self._busy, "", lesen_erlaubt=False)
        return sperre

    def _zeige_intern(self) -> None:
        self._aktualisiere_leiste()
        sperre = self._sperre_jetzt()
        self._sperre = sperre
        i = self.stapel.currentIndex()
        self._baue_flaeche(i)
        fl = self.flaechen[i]
        for schluessel, zeile in fl.zeilen.items():
            zeile.aktualisiere(self.modell.anzeige(schluessel, sperre))
        if fl.tabelle is not None:
            self._zeige_tabelle(fl, sperre)
        # Kopfleiste
        gelesen_moeglich = self._leser is not None
        frei = sperre is None
        lesen_ok = gelesen_moeglich and (sperre is None or sperre.lesen_erlaubt) and not self._busy
        self.btn_lesen.setEnabled(lesen_ok)
        self.btn_laden.setEnabled(
            frei and gelesen_moeglich and self._quelle_set and bool(self.pfad.text().strip())
        )
        self.btn_speichern.setEnabled(frei and gelesen_moeglich)
        self.btn_durchsuchen.setEnabled(frei)
        self.rb_set.setEnabled(frei)
        self.rb_neu.setEnabled(frei)
        n = self.modell.anzahl_aenderungen()
        self.btn_uebernehmen.setEnabled(frei and n > 0)
        grund = ""
        if sperre is not None:
            grund = sperre.grund
        elif not gelesen_moeglich:
            grund = GRUND_KEIN_LESER
        elif n == 0:
            grund = "Keine Änderung zum Übernehmen"
        self.lbl_grund.setText(grund)
        for b in (self.btn_uebernehmen, self.btn_lesen, self.btn_laden, self.btn_speichern):
            b.setAccessibleDescription(grund if not b.isEnabled() else "")
            b.setToolTip(grund if not b.isEnabled() else "")
        self.pfad.setVisible(self._quelle_set)
        self.btn_durchsuchen.setVisible(self._quelle_set)
        self.btn_laden.setVisible(self._quelle_set)
        self.lbl_stand.setText(self.modell.kopftext())
        self.lbl_set_zaehler.setText(self.modell.set_zaehler_text())
        # Reiterliste: Zählpunkte als Text
        for k, name in enumerate(REITER_NAMEN):
            zaehler = self.modell.reiter_zaehler(name)
            item = self.liste.item(k)
            if item is not None:
                text = f"{name}\n{zaehler}" if zaehler else name
                if item.text() != text:
                    item.setText(text)
                    item.setSizeHint(QSize(BREITE_REITERLISTE_PX - 4, 44 if zaehler else 32))
                item.setData(Qt.ItemDataRole.AccessibleTextRole, text.replace("\n", ", "))
        # Hinweisband
        hinweis: Hinweis | None
        alarm = self.leiste.hinweis()
        if alarm is not None:
            hinweis = alarm
        elif sperre is not None and sperre.art != "beschaeftigt":
            hinweis = hinweis_sperre(sperre)
        elif self._meldung is not None:
            hinweis = self._meldung
        elif self._busy:
            hinweis = Hinweis("E0", self._busy, "neutral")
        elif not self._quelle_set:
            hinweis = hinweis_quelle_neu()
        else:
            hinweis = None
        if self.hinweisband.zeige(hinweis) and hinweis is not None and hinweis.alarm:
            QApplication.alert(self)  # Alarm (Generator nicht bestätigt aus) auch ohne Blick darauf
        setze_eigenschaft(self.lbl_stand, "art", "fehler" if self.modell.anzahl_fehler() else "")
        # Leiste nach Änderungen der Eingaben (nicht übernommen) neu bewerten.
        self._aktualisiere_leiste()

    def _zeige_tabelle(self, fl: _ReiterFlaeche, sperre: Gesamtsperre | None) -> None:
        tabelle = fl.tabelle
        if tabelle is None:
            return
        reiter = fl.name
        kanaele = self.modell.kanal_anzahl()
        if tabelle.rowCount() != kanaele:
            tabelle.setze_kanaele(kanaele)
        for zeile in range(kanaele):
            kanal = zeile + 1
            schluessel = [s.vorlage.replace("<i>", str(kanal)) for s in tabelle.spalten]
            anzeigen = [self.modell.anzeige(k, sperre) for k in schluessel]
            name_feld = self.modell.felder.get(f"kanal.{kanal}.name")
            name = name_feld.ist if name_feld is not None and name_feld.ist_bekannt else None
            kopf = f"{kanal}: {name}" if name else f"Kanal {kanal}"
            tabelle.setze_zeile(
                zeile, kopf, anzeigen, self.modell.zeilen_status(kanal, reiter), schluessel
            )
        if fl.leer_label is not None:
            fl.leer_label.setVisible(not kanaele)
