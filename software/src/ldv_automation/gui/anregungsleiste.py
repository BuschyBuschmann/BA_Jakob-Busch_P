"""Anregungsleiste (R-092, PL-090 M10, Brief UI-K1, Kriterien UI-18 bis UI-30).

Feste Leiste am unteren Rand von :class:`~.einstellungen_reiter.EinstellungenSeite` (scrollt nicht
mit): Warnband, Punktwahl, Amplitude (nur Anzeige), Amplitudengrenze (Pflichteingabe, nie
vorbelegt, S-40), Start, Stopp, Bedingungsliste und Aussteuerungsbalken. Die Software setzt weder
Laser noch Messpunkt (S-41): Beides stellt der Nutzer in PSV selbst ein.

Die Leiste trifft **keine** Sicherheitsentscheidung. Sie zeigt das Ergebnis von
``Zustandsbild.probe_moeglich`` (Fachfunktion ``probe_moeglich()``, M9) samt Gründen und ruft nur
``setze_probe_messpunkt``, ``probe_start`` und ``probe_stopp`` der Sitzung auf. Sie kann den Start
zusätzlich **sperren** (nicht übernommene Änderungen, unbekannte Amplitude, fehlende
Amplitudengrenze), nie freigeben; die Steuerung prüft die Grenze beim Start erneut. Es
gibt kein Tastaturkürzel zum Starten (UI-30); Esc in der Leiste stoppt (UI-25).

Aussteuerung: Pegel in Prozent laut ``GetSignalAmplitudes``; Einheit und Kanalreihenfolge sind am
Gerät **unbestätigt** und so gekennzeichnet. „Übersteuert“ entscheidet
:attr:`~ldv_automation.geraet.schnittstelle.AussteuerungsLesung.ueber_maximalpegel` (> 100 %).
"""

from __future__ import annotations

import itertools
import math
import time
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QResizeEvent, QShortcut, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ldv_automation.darstellung.achsen import parse_zahl
from ldv_automation.gui import tokens as t
from ldv_automation.gui.anzeige import BandKnopf, Hinweis
from ldv_automation.gui.einstellungen_modell import MehrdeutigFehler, pruefe_eindeutig
from ldv_automation.gui.fassade import ProbeSteuerung
from ldv_automation.gui.stil import setze_eigenschaft
from ldv_automation.sitzung import (
    AMPLITUDE_OBERGRENZE_V,
    AnregungsAuftrag,
    ProbeGrenze,
    ProbeMoeglich,
    Zustandsbild,
    probe_grenze,
)

UMBRUCH_BREITE_PX = 1250
"""Unter dieser Breite bricht die Leiste in drei Zeilen um (Aussteuerung unter Bedingungen)."""
AUSSTEUERUNG_MIN_INTERVALL_S = 0.5
"""Höchstens zwei Aktualisierungen der Aussteuerung pro Sekunde (UI-28)."""
STOPP_WARTEZEIT_S = 20.0
"""Wartezeit beim Schließen auf den bestätigten Stopp (Stopp: bis zu 10 s plus Messzeit)."""
KANAL_NAMEN = ("Top", "Left", "Right")

TEXT_START = "Anregung starten"
TEXT_STOPP = "Stopp"
TEXT_WARNBAND = (
    "Achtung: Der Start schaltet den Generator ein. Laser und Messpunkt vorher in PSV selbst "
    "einstellen, die Software setzt beides nicht. Stopp ist jederzeit bedienbar (Esc in der "
    "Leiste)."
)
TEXT_PUNKT_HINWEIS = (
    "Angabe für das Protokoll. Die Software bewegt den Laser nicht und schaltet ihn nicht; "
    "Messpunkt und Laser stellen Sie in PSV selbst ein."
)
TEXT_GRENZE = "Amplitudengrenze:"
TEXT_GRENZE_HINWEIS = (
    f"Pflichteingabe in V, > 0 und höchstens {AMPLITUDE_OBERGRENZE_V:g} V, ohne Vorschlagswert. "
    "Eine kleinere Grenze in der Konfiguration des Messrechners gilt zusätzlich."
)
TEXT_GRENZE_FEHLT = "Amplitudengrenze fehlt (Pflichteingabe)"
TEXT_GRENZE_UNGUELTIG = (
    f"Amplitudengrenze ungültig (Zahl > 0, höchstens {AMPLITUDE_OBERGRENZE_V:g} V)"
)
TEXT_LAEUFT_GESPERRT = "Anregung läuft; zum Ändern stoppen und neu starten"
TEXT_STOPPE = "Stoppe … (bis zu 10 s plus Messzeit)"  # Frist ``Anregung.stop_frist_s``
TEXT_AUS_ZURUECKGELESEN = "Generator aus (zurückgelesen)"
TEXT_ALARM = "Generator nicht bestätigt aus – Shaker prüfen"
TEXT_FRAGE_SCHLIESSEN = "Anregung läuft – stoppen und schließen?"
TEXT_KEINE_DATEN = "keine Daten"
TEXT_UEBERSTEUERT = "übersteuert"
TEXT_AUSSTEUERUNG_HINWEIS = (
    "Pegel in % (Einheit und Kanalreihenfolge laut Polytec-Dokumentation, am Gerät unbestätigt)"
)
TEXT_KEIN_BACKEND = "Probe-Anregung ist mit dieser Sitzung nicht verfügbar"
TEXT_AENDERUNGEN = "Änderungen nicht übernommen (Einstellungen übernehmen)"
TEXT_AMPLITUDE_UNBEKANNT = "Amplitude nicht gesetzt (Generator-Wert fehlt oder ist 0)"
ZUSTAND_BEREIT = "Anregung aus"
GRUND_ALARM_BEFEHL = "Stopp konnte nicht gesendet werden"

# Phasen von ``ProbeStatus.phase`` (GUI importiert nur die Sitzung; ein Test vergleicht sie mit
# den Konstanten von ``ablauf.probe``).
PHASE_AUS = "aus"
PHASE_GESPERRT = "gesperrt"
PHASE_VORBEREITET = "vorbereitet"
PHASE_AUSGABE = "ausgabe"
PHASE_STOPPEND = "stoppend"
PHASE_BEENDET = "beendet"
PHASE_FEHLER = "fehler"
PHASE_UNKLAR = "unklar"
PHASEN_AKTIV = (PHASE_VORBEREITET, PHASE_AUSGABE, PHASE_STOPPEND, PHASE_FEHLER, PHASE_UNKLAR)
"""Phasen, in denen Einstellungen gesperrt sind und Start gesperrt bleibt."""
PHASEN_LAUFEND = (PHASE_VORBEREITET, PHASE_AUSGABE)


# --- Bedingungen (Qt-frei) ------------------------------------------------------------------------


@dataclass(frozen=True)
class Bedingung:
    """Eine Startbedingung der Liste: erfüllt oder mit Grund im Klartext."""

    schluessel: str
    label: str
    erfuellt: bool
    grund: str = ""

    @property
    def text(self) -> str:
        """Zeilentext mit Symbol: ``✓ Label`` bzw. ``✗ Grund`` (nie nur Farbe)."""
        if self.erfuellt:
            return f"{t.symbol('fertig')} {self.label}"
        return f"{t.symbol('fehler')} {self.grund}"


# (Schlüssel, Beschriftung, Textbruchstück des Grundes aus ``probe_moeglich``)
_BEDINGUNGEN = (
    ("einstellungen", "Einstellungen übernommen", "Einstellungen sind nicht gesetzt"),
    ("messpunkt", "Messpunkt gewählt", "kein Messpunkt gewählt"),
    ("verbindung", "Gerät verbunden", "nicht mit einem verwendbaren Gerät verbunden"),
    ("ruhe", "Keine Messung oder Anregung aktiv", "keine Ruhe"),
    ("sperre", "Betriebssperre gehalten", "Betriebssperre nicht gehalten"),
    ("amplitude", "Amplitude und Grenze angegeben", "Amplitudengrenze"),
)


def grenze_aus_eingabe(text: str) -> tuple[float | None, str]:
    """Amplitudengrenze aus dem Eingabefeld (S-40).

    Returns
    -------
    tuple of (float or None, str)
        Eingegebene Grenze in V und leerer Text oder ``None`` und Grund der Sperre. Die Grenze der
        Konfiguration wendet erst die Steuerung an (Minimum).
    """
    if not text.strip():
        return None, TEXT_GRENZE_FEHLT
    try:
        pruefe_eindeutig(text)
        grenze: ProbeGrenze = probe_grenze(parse_zahl(text))
    except MehrdeutigFehler as fehler:
        return None, f"Amplitudengrenze {fehler}"
    except ValueError:
        return None, TEXT_GRENZE_UNGUELTIG
    return grenze.wert_v, "" if grenze.wert_v is not None else TEXT_GRENZE_UNGUELTIG


def bedingungen(
    moeglich: ProbeMoeglich,
    *,
    aenderungen_offen: bool = False,
    amplitude_bekannt: bool = True,
    grund_grenze: str = "",
) -> tuple[Bedingung, ...]:
    """Bedingungsliste aus dem Ergebnis von ``probe_moeglich()`` (UI-19 bis UI-22).

    Die Entscheidung bleibt bei der Fachfunktion. ``aenderungen_offen``, ``amplitude_bekannt``
    und ``grund_grenze`` können nur zusätzlich ein Kreuz setzen (nicht übernommene Eingaben der
    Seite, fehlender Generatorwert, fehlende oder ungültige Amplitudengrenze); ein Grund, den
    keine Zeile erkennt, steht als eigene Zeile (fail-closed).
    """
    rest = list(moeglich.gruende)
    liste: list[Bedingung] = []
    for schluessel, label, bruchstueck in _BEDINGUNGEN:
        treffer = next((g for g in rest if bruchstueck in g), None)
        if treffer is not None:
            rest.remove(treffer)
            liste.append(Bedingung(schluessel, label, False, treffer))
        else:
            liste.append(Bedingung(schluessel, label, True))
    ersetzt = {
        "einstellungen": (aenderungen_offen, TEXT_AENDERUNGEN),
        "amplitude": (
            bool(grund_grenze) or not amplitude_bekannt,
            grund_grenze or TEXT_AMPLITUDE_UNBEKANNT,
        ),
    }
    for i, b in enumerate(liste):
        extra = ersetzt.get(b.schluessel)
        if extra is not None and extra[0] and b.erfuellt:
            liste[i] = Bedingung(b.schluessel, b.label, False, extra[1])
    liste.extend(Bedingung("weitere", g, False, g) for g in rest)
    return tuple(liste)


def zustand_der_anregung(bild: Zustandsbild, *, start_offen: bool, stopp_offen: bool) -> str:
    """Anzeigezustand: bereit, vorbereiten, laeuft, stoppt, fehler oder unklar."""
    phase = bild.probe.phase
    if stopp_offen or phase == PHASE_STOPPEND:
        return "stoppt"
    if phase == PHASE_FEHLER:
        return "fehler"
    if phase == PHASE_UNKLAR:
        return "unklar"
    if phase == PHASE_AUSGABE:
        return "laeuft"
    if phase == PHASE_VORBEREITET or start_offen:
        return "vorbereiten"
    return "bereit"


def pegel_text(pegel: float | None) -> str:
    """Prozentzahl als Text (``52,0 %``) oder „keine Daten“."""
    if pegel is None or not math.isfinite(pegel):
        return TEXT_KEINE_DATEN
    return f"{pegel:.1f}".replace(".", ",") + " %"


def ist_uebersteuert(lesung: object | None, pegel: float | None) -> bool:
    """Übersteuerung nach der Fachlogik (``AussteuerungsLesung.ueber_maximalpegel``).

    Die Schwelle steckt in der Lesung des Geräts; die Oberfläche erfindet keine eigene. Für einen
    einzelnen Kanal wird eine Lesung gleichen Typs mit nur diesem Pegel befragt.
    """
    if lesung is None or pegel is None or not math.isfinite(pegel):
        return False
    einzeln = type(lesung)(pegel_prozent=(pegel,))  # type: ignore[call-arg]
    return bool(getattr(einzeln, "ueber_maximalpegel", False))


def _gueltig(wert: object) -> float | None:
    if isinstance(wert, bool) or not isinstance(wert, int | float):
        return None
    return float(wert) if math.isfinite(wert) else None


# --- Widgets -----------------------------------------------------------------------------------


class AussteuerungsBalken(QWidget):
    """Balken mit Prozentzahl als Text und Text „übersteuert“ (UI-27), feste Größe (UI-28)."""

    def __init__(self, name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.name = name
        self.setObjectName(f"balken_{name.lower()}")
        zeile = QHBoxLayout(self)
        zeile.setContentsMargins(0, 0, 0, 0)
        zeile.setSpacing(3)
        self.lbl_name = QLabel(name)
        self.lbl_name.setFixedWidth(self.fontMetrics().horizontalAdvance("Right") + 4)
        self.balken = QProgressBar()
        self.balken.setRange(0, 100)
        self.balken.setTextVisible(False)
        self.balken.setFixedSize(90, 14)
        self.balken.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.lbl_text = QLabel()
        breit = max(
            self.fontMetrics().horizontalAdvance(s)
            for s in (TEXT_KEINE_DATEN, "100,0 %", "9999,9 %")
        )
        self.lbl_text.setFixedWidth(breit + 2)
        self.lbl_ueber = QLabel()
        self.lbl_ueber.setObjectName(f"balken_{name.lower()}_ueber")
        self.lbl_ueber.setFixedWidth(self.fontMetrics().horizontalAdvance(TEXT_UEBERSTEUERT) + 4)
        for w in (self.lbl_name, self.balken, self.lbl_text, self.lbl_ueber):
            zeile.addWidget(w)
        self.setze(None)

    def setze(self, pegel: float | None, *, ueber: bool = False) -> None:
        """Zeigt ``pegel`` (Prozent) oder „keine Daten“; ändert nie Größe oder Fokus."""
        text = pegel_text(pegel)
        self.balken.setValue(0 if pegel is None else int(max(0.0, min(100.0, pegel))))
        self.lbl_text.setText(text)
        self.lbl_ueber.setText(TEXT_UEBERSTEUERT if ueber else "")
        setze_eigenschaft(self.balken, "ueber", "true" if ueber else "false")
        setze_eigenschaft(self.lbl_ueber, "art", "fehler" if ueber else "")
        beschreibung = f"{self.name}: {text}" + (f", {TEXT_UEBERSTEUERT}" if ueber else "")
        self.setAccessibleName(beschreibung)
        self.setToolTip(
            f"{beschreibung}. Schwelle: 100 % des Maximalpegels "
            "(Einheit und Kanalzuordnung am Gerät unbestätigt)"
        )

    @property
    def text(self) -> str:
        """Angezeigter Pegeltext."""
        return str(self.lbl_text.text())

    @property
    def uebersteuert_text(self) -> str:
        """Text „übersteuert“ oder leer."""
        return str(self.lbl_ueber.text())


class Anregungsleiste(QWidget):
    """Anregungsleiste mit Warnband (R-092, UI-18 bis UI-30).

    Parameters
    ----------
    sitzung : object
        Sitzung; unterstützt sie :class:`~.fassade.ProbeSteuerung`, sind Punktwahl, Start und Stopp
        verdrahtet, sonst bleibt der Start gesperrt (mit Grund).
    uhr : callable
        Monotone Uhr in Sekunden (Tests ersetzen sie; Takt der Aussteuerung, UI-28).

    Signals
    -------
    zum_generator
        Der Link „im Reiter Generator ändern“ wurde bedient.
    zustand_geaendert
        Eine Bedienung (Punktwahl, Start, Stopp, Quittierung) hat den Zustand geändert; die
        Seite zeigt dann Sperren und Hinweisband sofort neu.
    """

    zum_generator = Signal()
    zustand_geaendert = Signal()

    def __init__(
        self,
        sitzung: object,
        *,
        uhr: Callable[[], float] = time.monotonic,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("anregungsleiste")
        self._steuerung: ProbeSteuerung | None = (
            sitzung if isinstance(sitzung, ProbeSteuerung) else None
        )
        self._uhr = uhr
        self._bild: Zustandsbild | None = None
        self._start_nr: int | None = None
        self._stopp_nr: int | None = None
        self._meldung = ""
        self._stopp_fehler = ""
        self._quittiert: tuple[int, str] | None = None
        self._start_fehler_gesperrt = False
        self._amplitude_v: float | None = None
        self._offset_v = 0.0
        self._aenderungen_offen = False
        self._messpunkte: int | None = -1
        self._schmal: bool | None = None
        self._phase_zuletzt: str | None = None
        self._aussteuerung_zeit = -math.inf
        self._intern = False
        self._start_gruende = ""
        self._baue()
        self._zeige_zustand(None)

    # --- Aufbau ----------------------------------------------------------------------------

    def _baue(self) -> None:
        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(0, 0, 0, 0)
        aussen.setSpacing(0)
        self.warnband = QFrame()
        self.warnband.setObjectName("anregung_warnband")
        self.warnband.setStyleSheet(
            f"QFrame#anregung_warnband {{ background: {t.C_WARN_BG};"
            f" border-top: 2px solid {t.C_WARN_RAND}; border-bottom: 1px solid {t.C_WARN_RAND}; }}"
        )
        wl = QHBoxLayout(self.warnband)
        wl.setContentsMargins(t.FENSTERRAND_PX, 2, t.FENSTERRAND_PX, 2)
        self.lbl_warnband = QLabel(f"{t.symbol('warnung')} {TEXT_WARNBAND}")
        self.lbl_warnband.setObjectName("anregung_warnband_text")
        self.lbl_warnband.setWordWrap(True)
        wl.addWidget(self.lbl_warnband)
        aussen.addWidget(self.warnband)

        self.rahmen = QFrame()
        self.rahmen.setObjectName("anregungsleiste_rahmen")
        self.rahmen.setStyleSheet(
            f"QFrame#anregungsleiste_rahmen {{ background: {t.C_LEISTE};"
            f" border-top: 1px solid {t.C_LINIE}; }}"
            f"QProgressBar {{ border: 1px solid {t.C_LINIE}; background: {t.C_FLAECHE}; }}"
            f"QProgressBar::chunk {{ background: {t.C_AKZENT}; }}"
            f'QProgressBar[ueber="true"]::chunk {{ background: {t.C_FEHLER}; }}'
        )
        aussen.addWidget(self.rahmen)
        self._raster = QGridLayout(self.rahmen)
        self._raster.setContentsMargins(t.FENSTERRAND_PX, 4, t.FENSTERRAND_PX, 4)
        self._raster.setHorizontalSpacing(16)
        self._raster.setVerticalSpacing(4)
        self._raster.setColumnStretch(0, 1)

        # Zeile 1: Punktwahl, Amplitude, Start, Stopp
        steuer = QHBoxLayout()
        steuer.setSpacing(8)
        titel = QLabel("Probe-Anregung")
        titel.setStyleSheet("font-weight: bold;")
        self.cb_punkt = QComboBox()
        self.cb_punkt.setObjectName("anregung_punkt")
        self.cb_punkt.setAccessibleName("Messpunkt der Probe-Anregung")
        self.cb_punkt.setToolTip(TEXT_PUNKT_HINWEIS)
        self.cb_punkt.currentIndexChanged.connect(self._punkt_gewaehlt)
        self.lbl_amplitude = QLabel()
        self.lbl_amplitude.setObjectName("anregung_amplitude")
        self.lbl_amplitude_hinweis = QLabel()
        self.lbl_amplitude_hinweis.setObjectName("anregung_amplitude_hinweis")
        self.lbl_amplitude_hinweis.setProperty("art", "gedaempft")
        self.lbl_grenze = QLabel(TEXT_GRENZE)
        # Pflichtfeld ohne Vorschlagswert (S-40): leer, bis der Nutzer eine Grenze eingibt.
        self.ed_grenze = QLineEdit()
        self.ed_grenze.setObjectName("anregung_grenze")
        self.ed_grenze.setAccessibleName("Amplitudengrenze der Probe-Anregung in V, Pflichteingabe")
        self.ed_grenze.setToolTip(TEXT_GRENZE_HINWEIS)
        self.ed_grenze.setFixedWidth(self.fontMetrics().horizontalAdvance("000000") + 16)
        self.ed_grenze.textChanged.connect(self._grenze_geaendert)
        self.lbl_grenze.setBuddy(self.ed_grenze)
        self.btn_generator = QPushButton("im Reiter Generator ändern")
        self.btn_generator.setObjectName("anregung_generator_link")
        self.btn_generator.setFlat(True)
        self.btn_generator.setAutoDefault(False)
        self.btn_generator.clicked.connect(self.zum_generator)
        self.btn_start = QPushButton(TEXT_START)
        self.btn_start.setObjectName("btn_anregung_start")
        self.btn_start.setProperty("art", "primaer_gefuellt")
        # Kein Tastaturkürzel, kein „&“ im Text; nur Klick oder Leertaste/Enter im Fokus (UI-30).
        self.btn_start.setAutoDefault(True)
        self.btn_start.setDefault(False)
        self.btn_start.clicked.connect(self._start)
        self.btn_stopp = QPushButton(TEXT_STOPP)
        self.btn_stopp.setObjectName("btn_anregung_stopp")
        self.btn_stopp.setAutoDefault(False)
        self.btn_stopp.clicked.connect(self._stopp)
        zeile: tuple[QWidget, ...] = (
            titel,
            self.cb_punkt,
            self.lbl_amplitude,
            self.btn_generator,
            self.lbl_grenze,
            self.ed_grenze,
            QLabel("V"),
        )
        for w in zeile:
            steuer.addWidget(w)
        steuer.addStretch(1)
        steuer.addWidget(self.btn_start)
        steuer.addWidget(self.btn_stopp)
        self._raster.addLayout(steuer, 0, 0, 1, 2)

        # Bedingungsblock: Zustandstext und Liste (zwei Zeilen zu je vier Einträgen)
        self.bedingungsblock = QWidget()
        bl = QVBoxLayout(self.bedingungsblock)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(2)
        self.lbl_zustand = QLabel()
        self.lbl_zustand.setObjectName("anregung_zustand")
        self.lbl_zustand.setWordWrap(True)
        self.lbl_zustand.setAccessibleName("Zustand der Anregung")
        self.lbl_amplitude_hinweis.setWordWrap(True)
        bl.addWidget(self.lbl_amplitude_hinweis)
        bl.addWidget(self.lbl_zustand)
        self._bed_raster = QGridLayout()
        self._bed_raster.setContentsMargins(0, 0, 0, 0)
        self._bed_raster.setHorizontalSpacing(12)
        bl.addLayout(self._bed_raster)
        self.bedingung_labels: list[QLabel] = []

        # Aussteuerung
        self.aussteuerung = QWidget()
        self.aussteuerung.setObjectName("anregung_aussteuerung")
        al = QVBoxLayout(self.aussteuerung)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(2)
        kopf = QLabel("Aussteuerung")
        kopf.setStyleSheet("font-weight: bold;")
        kopf.setToolTip(TEXT_AUSSTEUERUNG_HINWEIS)
        al.addWidget(kopf)
        self.balken: dict[str, AussteuerungsBalken] = {}
        for name in KANAL_NAMEN:
            b = AussteuerungsBalken(name)
            self.balken[name] = b
            al.addWidget(b)
        hinweis = QLabel("Pegel in %, Einheit und Kanalreihenfolge am Gerät unbestätigt")
        hinweis.setProperty("art", "gedaempft")
        hinweis.setWordWrap(True)
        al.addWidget(hinweis)
        self._raster.addWidget(self.bedingungsblock, 1, 0)
        self._raster.addWidget(self.aussteuerung, 1, 1)

        kuerzel = QShortcut(QKeySequence("Esc"), self)
        kuerzel.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        kuerzel.activated.connect(self._esc)
        for vorher, nachher in itertools.pairwise(self.fokuskette()):
            self.setTabOrder(vorher, nachher)

    # --- Zugriff -----------------------------------------------------------------------------

    def fokuskette(self) -> tuple[QWidget, ...]:
        """Alle Bedienelemente in Tab-Reihenfolge; die Seite reiht sie hinter ihre Felder."""
        return (self.cb_punkt, self.btn_generator, self.ed_grenze, self.btn_start, self.btn_stopp)

    @property
    def zeilen(self) -> int:
        """Zahl der Zeilen der Leiste: 2 ab 1250 px Breite, sonst 3 (UI-30)."""
        return 3 if self._schmal else 2

    def sperrt_einstellungen(self) -> bool:
        """Gibt ``True`` zurück, solange Einstellungen gesperrt sind (Anregung nicht ``aus``)."""
        bild = self._bild
        if bild is None:
            return False
        if self._start_nr is not None or self._stopp_nr is not None:
            return True
        return bild.probe.phase in PHASEN_AKTIV or bild.probe_aktiv

    def anregung_aktiv(self) -> bool:
        """Gibt ``True`` zurück, wenn eine Anregung läuft oder nicht sicher gestoppt ist."""
        return self.sperrt_einstellungen()

    def status_text(self) -> str:
        """Text für die Statuszeile des Hauptfensters (leer, wenn keine Anregung aktiv)."""
        bild = self._bild
        if bild is None:
            return ""
        zustand = zustand_der_anregung(
            bild, start_offen=self._start_nr is not None, stopp_offen=self._stopp_nr is not None
        )
        return {
            "laeuft": "Anregung läuft",
            "vorbereiten": "Anregung: Vorbereiten",
            "stoppt": "Anregung: Stoppe …",
            "fehler": "Anregung: Fehler, Generator nicht bestätigt aus",
            "unklar": "Anregung: Zustand unklar, Generator nicht bestätigt aus",
        }.get(zustand, "")

    def hinweis(self) -> Hinweis | None:
        """Roter Alarm für das Hinweisband, bis quittiert (UI-26); sonst ``None``."""
        if self._stopp_fehler:
            return self._alarm(f"{TEXT_ALARM} ({GRUND_ALARM_BEFEHL}: {self._stopp_fehler})")
        bild = self._bild
        if bild is None or not self._alarm_offen(bild):
            return None
        return self._alarm(TEXT_ALARM)

    @staticmethod
    def _alarm(text: str) -> Hinweis:
        return Hinweis(
            "E10",
            f"{t.symbol('fehler')} {text}",
            "fehler",
            (BandKnopf("quittieren", "Quittieren", primaer=True),),
            alarm=True,
        )

    def _alarm_offen(self, bild: Zustandsbild) -> bool:
        p = bild.probe
        unbestaetigt = p.phase in (PHASE_FEHLER, PHASE_UNKLAR) or (
            p.phase == PHASE_BEENDET
            and p.stopp is not None
            and p.stopp.generator_aus_gelesen is False
        )
        return unbestaetigt and self._quittiert != (p.anfrage, p.phase)

    def quittiere(self) -> None:
        """Quittiert den Alarm (der Zustand bleibt sichtbar, Stopp bleibt bedienbar)."""
        self._stopp_fehler = ""
        bild = self._bild
        if bild is not None:
            self._quittiert = (bild.probe.anfrage, bild.probe.phase)

    # --- Aktualisierung ---------------------------------------------------------------------

    def aktualisiere(
        self,
        bild: Zustandsbild,
        *,
        amplitude_v: object = None,
        offset_v: object = None,
        aenderungen_offen: bool = False,
    ) -> None:
        """Zeigt Zustand, Bedingungen und Aussteuerung (vom Takt der Seite gerufen)."""
        self._bild = bild
        amp = _gueltig(amplitude_v)
        self._amplitude_v = amp if amp is not None and amp > 0 else None
        off = _gueltig(offset_v)
        self._offset_v = 0.0 if off is None else off
        self._aenderungen_offen = aenderungen_offen
        fertig = bild.probe_befehle_fertig
        if self._start_nr is not None and fertig >= self._start_nr:
            self._start_nr = None
        if self._stopp_nr is not None and fertig >= self._stopp_nr:
            self._stopp_nr = None
        self._intern = True
        try:
            self._zeige_zustand(bild)
        finally:
            self._intern = False

    def _punkte_fuellen(self, bild: Zustandsbild) -> None:
        stand = bild.geraete_stand
        anzahl = stand.messpunkte if stand is not None else None
        if anzahl != self._messpunkte:
            self._messpunkte = anzahl
            self.cb_punkt.clear()
            self.cb_punkt.addItem("– kein Punkt gewählt –", None)
            for n in range(1, (anzahl or 0) + 1):
                self.cb_punkt.addItem(f"Punkt {n}", n)
        gewaehlt = bild.probe_messpunkt
        index = 0 if gewaehlt is None else self.cb_punkt.findData(gewaehlt)
        if index >= 0 and index != self.cb_punkt.currentIndex():
            self.cb_punkt.setCurrentIndex(index)

    def _bedingungen(self, bild: Zustandsbild) -> tuple[Bedingung, ...]:
        return bedingungen(
            bild.probe_moeglich,
            aenderungen_offen=self._aenderungen_offen,
            amplitude_bekannt=self._amplitude_v is not None,
            grund_grenze=grenze_aus_eingabe(self.ed_grenze.text())[1],
        )

    def _zeige_zustand(self, bild: Zustandsbild | None) -> None:
        if bild is None:
            for w in (self.btn_start, self.btn_stopp, self.cb_punkt, self.ed_grenze):
                w.setEnabled(False)
            self.lbl_zustand.setText(ZUSTAND_BEREIT)
            return
        self._punkte_fuellen(bild)
        zustand = zustand_der_anregung(
            bild, start_offen=self._start_nr is not None, stopp_offen=self._stopp_nr is not None
        )
        aktiv = self.sperrt_einstellungen()
        liste = self._bedingungen(bild)
        self._zeige_bedingungen(liste)
        offen = [b.grund for b in liste if not b.erfuellt]
        if self._steuerung is None:
            offen = [TEXT_KEIN_BACKEND, *offen]
        if self._start_fehler_gesperrt:
            offen.append(
                "Start ist nach einem Fehler gesperrt (Stopp auslösen oder Messpunkt neu wählen)"
            )
        frei = not offen and bild.probe_moeglich.moeglich and not aktiv
        self.btn_start.setEnabled(frei)
        self._start_gruende = "; ".join(offen)
        self.btn_start.setAccessibleDescription("" if frei else self._start_gruende)
        self.btn_start.setToolTip("" if frei else self._start_gruende)
        # Stopp ist in jedem Zustand bedienbar, sobald es einen Weg gibt (UI-25).
        self.btn_stopp.setEnabled(self._steuerung is not None)
        setze_eigenschaft(self.btn_stopp, "art", "gefahr" if aktiv else "")
        self.btn_stopp.setAccessibleDescription(
            "Stoppt die Anregung und liest den Generator zurück"
        )
        self.cb_punkt.setEnabled(not aktiv and self._steuerung is not None)
        self.ed_grenze.setEnabled(not aktiv and self._steuerung is not None)
        self.btn_generator.setEnabled(not aktiv)
        self._zeige_amplitude(aktiv)
        self.lbl_zustand.setText(self._zustandstext(bild, zustand))
        setze_eigenschaft(
            self.lbl_zustand, "art", "fehler" if zustand in ("fehler", "unklar") else ""
        )
        self._zeige_aussteuerung(bild, zustand)

    def _zeige_amplitude(self, aktiv: bool) -> None:
        a = self._amplitude_v
        text = "Amplitude: " + (f"{a:.3g} V".replace(".", ",") if a is not None else "unbekannt")
        self.lbl_amplitude.setText(text)
        self.lbl_amplitude.setAccessibleName(text)
        hinweis = TEXT_LAEUFT_GESPERRT if aktiv else ""
        self.lbl_amplitude_hinweis.setText(hinweis)
        self.lbl_amplitude.setAccessibleDescription(hinweis)

    def _zustandstext(self, bild: Zustandsbild, zustand: str) -> str:
        p = bild.probe
        if self._meldung:
            return self._meldung
        if zustand == "vorbereiten":
            return "Vorbereiten …"
        if zustand == "laeuft":
            return "Anregung läuft"
        if zustand == "stoppt":
            return TEXT_STOPPE
        if zustand in ("fehler", "unklar"):
            return (
                f"{t.symbol('fehler')} {p.meldung or 'Fehler'} – Generator möglicherweise noch an; "
                "Stopp erneut auslösen."
            )
        if p.phase == PHASE_BEENDET:
            return f"{t.symbol('fertig')} {TEXT_AUS_ZURUECKGELESEN}"
        if p.phase == PHASE_GESPERRT and p.meldung:
            return f"{t.symbol('warnung')} Start abgelehnt: {p.meldung}"
        return ZUSTAND_BEREIT

    def _zeige_bedingungen(self, liste: tuple[Bedingung, ...]) -> None:
        while len(self.bedingung_labels) < len(liste):
            lbl = QLabel()
            lbl.setWordWrap(True)
            lbl.setObjectName(f"anregung_bedingung_{len(self.bedingung_labels)}")
            i = len(self.bedingung_labels)
            self._bed_raster.addWidget(lbl, i // 4, i % 4)
            self.bedingung_labels.append(lbl)
        for i, lbl in enumerate(self.bedingung_labels):
            if i < len(liste):
                b = liste[i]
                lbl.setText(b.text)
                lbl.setAccessibleName(
                    f"{b.label}: erfüllt" if b.erfuellt else f"{b.label}: nicht erfüllt, {b.grund}"
                )
                setze_eigenschaft(lbl, "art", "" if b.erfuellt else "fehler")
                lbl.setVisible(True)
            else:
                lbl.setVisible(False)

    def _zeige_aussteuerung(self, bild: Zustandsbild, zustand: str) -> None:
        phase = bild.probe.phase
        jetzt = self._uhr()
        wechsel = phase != self._phase_zuletzt
        if not wechsel and jetzt - self._aussteuerung_zeit < AUSSTEUERUNG_MIN_INTERVALL_S:
            return
        self._phase_zuletzt = phase
        self._aussteuerung_zeit = jetzt
        lesung = bild.probe.aussteuerung if phase in PHASEN_LAUFEND else None
        werte: tuple[float | None, ...] = lesung.pegel_prozent if lesung is not None else ()
        for i, name in enumerate(KANAL_NAMEN):
            pegel = werte[i] if i < len(werte) else None
            self.balken[name].setze(pegel, ueber=ist_uebersteuert(lesung, pegel))

    # --- Bedienung ---------------------------------------------------------------------------

    def _grenze_geaendert(self, _text: str) -> None:
        """Bewertet die Startbedingungen nach jeder Eingabe der Amplitudengrenze neu."""
        if self._bild is None:
            return
        self._intern = True
        try:
            self._zeige_zustand(self._bild)
        finally:
            self._intern = False

    def _punkt_gewaehlt(self, _index: int) -> None:
        """Wählt den Messpunkt (nur Angabe der Software, bewegt den Laser nicht, UI-23)."""
        if self._intern or self._steuerung is None:
            return
        self._start_fehler_gesperrt = False
        nummer = self.cb_punkt.currentData()
        try:
            self._steuerung.setze_probe_messpunkt(nummer if isinstance(nummer, int) else None)
        except ValueError as fehler:
            self._meldung = f"{t.symbol('fehler')} Messpunkt nicht gesetzt: {fehler}"
        else:
            self._meldung = ""
        if self._bild is not None:
            self._intern = True
            try:
                self._zeige_zustand(self._bild)
            finally:
                self._intern = False
        self.zustand_geaendert.emit()

    def _start(self) -> None:
        """Start nur bei freigegebener Fachfunktion; erneute Prüfung am frischen Zustandsbild."""
        steuerung = self._steuerung
        if steuerung is None or not self.btn_start.isEnabled():
            return
        bild = steuerung.zustandsbild()
        liste = self._bedingungen(bild)
        grenze, _ = grenze_aus_eingabe(self.ed_grenze.text())
        amplitude = self._amplitude_v
        if (
            amplitude is None
            or grenze is None
            or not bild.probe_moeglich.moeglich
            or any(not b.erfuellt for b in liste)
            or bild.probe.phase in PHASEN_AKTIV
        ):
            self.aktualisiere(
                bild,
                amplitude_v=self._amplitude_v,
                offset_v=self._offset_v,
                aenderungen_offen=self._aenderungen_offen,
            )
            return
        self._meldung = ""
        try:
            self._start_nr = steuerung.probe_start(
                AnregungsAuftrag(amplitude_v=amplitude, offset_v=self._offset_v),
                amplitude_max_v=grenze,
            )
        except ValueError as fehler:
            self._start_nr = None
            self._meldung = f"{t.symbol('fehler')} Start nicht möglich: {fehler}"
        except Exception as fehler:  # nie still: Fehler anzeigen, Start bleibt gesperrt
            self._start_nr = None
            text = str(fehler) or type(fehler).__name__
            self._meldung = f"{t.symbol('fehler')} Start fehlgeschlagen: {text}"
            self._start_fehler_gesperrt = True
        self.aktualisiere(
            steuerung.zustandsbild(),
            amplitude_v=self._amplitude_v,
            offset_v=self._offset_v,
            aenderungen_offen=self._aenderungen_offen,
        )
        self.zustand_geaendert.emit()

    def _stopp(self) -> None:
        """Stoppt die Anregung (jederzeit, auch bei Fehler und in „Vorbereiten“)."""
        steuerung = self._steuerung
        if steuerung is None:
            return
        self._meldung = ""
        self._start_fehler_gesperrt = False
        self._quittiert = None  # jeder neue Stoppbefehl alarmiert bei Misserfolg erneut
        try:
            self._stopp_nr = steuerung.probe_stopp()
            self._stopp_fehler = ""
        except Exception as fehler:  # Stoppfehler muss sichtbar werden, nie still
            self._stopp_nr = None
            self._stopp_fehler = str(fehler) or type(fehler).__name__
        if self._bild is not None:
            self.aktualisiere(
                steuerung.zustandsbild(),
                amplitude_v=self._amplitude_v,
                offset_v=self._offset_v,
                aenderungen_offen=self._aenderungen_offen,
            )
        self.zustand_geaendert.emit()

    def _esc(self) -> None:
        """Esc in der Leiste löst Stopp aus (UI-25), solange eine Anregung aktiv ist."""
        if self.anregung_aktiv():
            self._stopp()

    def stoppe_und_warte(self, warte_s: float = STOPP_WARTEZEIT_S) -> bool:
        """Stoppt und wartet auf die Bestätigung (Fenster schließen, UI-29).

        Returns
        -------
        bool
            ``True``, wenn der Generator als aus bestätigt ist; sonst ``False`` (das Fenster
            bleibt dann offen, der Alarm steht).
        """
        steuerung = self._steuerung
        if steuerung is None:
            return not self.anregung_aktiv()
        self._stopp()
        if self._stopp_fehler:
            return False
        ende = self._uhr() + warte_s
        while True:
            bild = steuerung.zustandsbild()
            self.aktualisiere(
                bild,
                amplitude_v=self._amplitude_v,
                offset_v=self._offset_v,
                aenderungen_offen=self._aenderungen_offen,
            )
            if self._stopp_nr is None and bild.probe.phase in (
                PHASE_AUS,
                PHASE_BEENDET,
                PHASE_GESPERRT,
            ):
                return True
            if bild.probe.phase in (PHASE_FEHLER, PHASE_UNKLAR) and self._stopp_nr is None:
                return False
            if self._uhr() >= ende:
                return False
            app = QApplication.instance()
            if app is not None:
                app.processEvents()
            time.sleep(0.05)

    # --- Umbruch -------------------------------------------------------------------------------

    def _ordne(self) -> None:
        schmal = self.width() < UMBRUCH_BREITE_PX
        if schmal == self._schmal:
            return
        self._schmal = schmal
        self._raster.removeWidget(self.aussteuerung)
        if schmal:
            self._raster.addWidget(self.aussteuerung, 2, 0, 1, 2)
        else:
            self._raster.addWidget(self.aussteuerung, 1, 1)
        self._raster.setColumnStretch(1, 0 if schmal else 1)
        self.updateGeometry()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802  # Qt-Name
        """Wechselt zwischen zwei und drei Zeilen (UI-30)."""
        super().resizeEvent(event)
        self._ordne()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802  # Qt-Name
        """Ordnet beim ersten Anzeigen nach der Breite an."""
        super().showEvent(event)
        self._ordne()
