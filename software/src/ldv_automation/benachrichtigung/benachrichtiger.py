"""Benachrichtiger: nicht blockierender Versand an mehrere Kanäle (R-025, Plan A6).

Sicherheitsvertrag (der Versand darf die Messung nie stören):

* :meth:`Benachrichtiger.melde` wird im Geräte-Thread gerufen, legt die Nachricht nur per
  ``put_nowait`` in eine **begrenzte Warteschlange je Kanal** (Überlauf: verwerfen und zählen) und
  fängt jede Ausnahme. Es wartet nie auf Netz, Outlook oder eine Sperre, die ein Worker hält.
* Je Kanal läuft ein eigener Daemon-Worker; Kanäle laufen parallel, es gibt keinen Rückfall von
  einem Kanal auf den anderen.
* Jede Übergabe läuft in einem eigenen Thread mit Frist (``frist_s``). Überschreitet sie die
  Frist, ist das Ergebnis ``ZEITLIMIT`` und der Kanal gilt als hängend: Folgenachrichten werden
  ``VERWORFEN``, bis der hängende Aufruf zurückkehrt.
* Zustellfehler sind Ergebnisse (:class:`~.modell.Zustellung`), nie Ausnahmen nach außen.
* :meth:`Benachrichtiger.schliesse` wartet beim Sitzungsende höchstens ``frist_s`` auf
  ausstehende Nachrichten.

Der Status ``UEBERGEBEN`` heißt nur: an den Kanal übergeben; ob die Nachricht den Empfänger
erreicht, ist nicht bekannt.
"""

from __future__ import annotations

import dataclasses
import queue
import threading
import time
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from ldv_automation.benachrichtigung.adressbuch import (
    Adressbuch,
    AdressbuchFehler,
    speichere_standard,
)
from ldv_automation.benachrichtigung.kanal import Kanal
from ldv_automation.benachrichtigung.modell import (
    Anlass,
    Empfaenger,
    Nachricht,
    ZustellStatus,
    Zustellung,
    bereinige_ausnahmetext,
)

FRIST_STANDARD_S = 30.0
"""Frist je Zustellung in s (unbelegte Annahme; in der Konfiguration 1 bis 300 s)."""

QUEUE_GROESSE = 100
"""Größe der Warteschlange je Kanal (Annahme; Überlauf verwirft und zählt)."""

HISTORIE_GROESSE = 500
"""Anzahl der gemerkten Zustellungen (:meth:`Benachrichtiger.zustellungen`)."""

_TAKT_S = 0.05
"""Wartetakt der Worker und des Fristwartens in s."""


class Zeitquelle(Protocol):
    """Liefert die aktuelle lokale Zeit (z. B. ``ablauf.uhr.Uhr``, ohne diese zu importieren)."""

    def jetzt(self) -> datetime:
        """Aktuelle zeitzonenbehaftete Uhrzeit."""
        ...


class _Echtzeit:
    def jetzt(self) -> datetime:
        return datetime.now().astimezone()


@dataclass(frozen=True)
class _Arbeit:
    nachricht: Nachricht
    nummer: int
    empfaenger: tuple[Empfaenger, ...]


@dataclass
class _Versuch:
    fertig: threading.Event = field(default_factory=threading.Event)
    fehler: str | None = None


@dataclass
class _KanalStand:
    kanal: Kanal
    arbeit: queue.Queue[_Arbeit]
    thread: threading.Thread | None = None
    haengender_versuch: _Versuch | None = None  # nur der Worker dieses Kanals schreibt


class Benachrichtiger:
    """Verteilt Nachrichten an alle Kanäle, ohne den Aufrufer je zu blockieren.

    Parameters
    ----------
    kanaele : sequence of Kanal
        Mindestens ein Kanal; Namen eindeutig.
    adressbuch : Adressbuch
        Empfänger; die Wahl startet mit ``adressbuch.standard``.
    frist_s : float
        Frist je Zustellung in s (endlich, > 0).
    uhr : object with ``jetzt()``, optional
        Zeitquelle für Nachricht und Zustellung (Standard: lokale Echtzeit). Die Frist misst
        immer die echte Zeit (``time.monotonic``), weil sie echte Threads begrenzt.
    queue_groesse : int
        Größe der Warteschlange je Kanal.
    rueckruf : callable, optional
        Wird im Worker-Thread mit jeder fertigen :class:`~.modell.Zustellung` gerufen; Ausnahmen
        darin werden gefangen (kann auch später mit :meth:`setze_rueckruf` gesetzt werden).

    Raises
    ------
    ValueError
        Ohne Kanal, bei doppeltem Kanalnamen, nicht endlicher oder nicht positiver Frist oder
        Queue-Größe < 1.
    """

    def __init__(
        self,
        kanaele: Sequence[Kanal],
        adressbuch: Adressbuch,
        *,
        frist_s: float = FRIST_STANDARD_S,
        uhr: Zeitquelle | None = None,
        queue_groesse: int = QUEUE_GROESSE,
        rueckruf: Callable[[Zustellung], None] | None = None,
    ) -> None:
        namen = [k.name for k in kanaele]
        if not namen:
            raise ValueError("Benachrichtiger: mindestens ein Kanal nötig")
        if len(set(namen)) != len(namen):
            raise ValueError(f"Benachrichtiger: Kanalnamen nicht eindeutig: {namen}")
        if isinstance(frist_s, bool) or not 0 < frist_s < float("inf"):
            raise ValueError(f"Benachrichtiger: frist_s muss endlich und > 0 sein, ist {frist_s!r}")
        if queue_groesse < 1:
            raise ValueError("Benachrichtiger: queue_groesse muss >= 1 sein")
        self._adressbuch = adressbuch
        self._frist_s = float(frist_s)
        self._uhr: Zeitquelle = uhr or _Echtzeit()
        self._rueckruf = rueckruf
        self._stand = {k.name: _KanalStand(k, queue.Queue(queue_groesse)) for k in kanaele}
        self._sperre = threading.Lock()
        self._speicher_sperre = threading.Lock()  # höchstens ein Speichern des Standards
        self._offen_bedingung = threading.Condition(threading.Lock())
        self._offen = 0
        self._nummer = 0
        self._gewaehlt: tuple[Empfaenger, ...] = adressbuch.empfaenger(adressbuch.standard)
        self._historie: deque[Zustellung] = deque(maxlen=HISTORIE_GROESSE)
        self._ueberlauf = 0
        self._interne_fehler = 0
        self._geschlossen = False
        self._abbruch = threading.Event()

    # --- Einstellungen und Auskunft --------------------------------------------------------

    @property
    def frist_s(self) -> float:
        """Frist je Zustellung in s."""
        return self._frist_s

    @property
    def kanalnamen(self) -> tuple[str, ...]:
        """Namen der Kanäle."""
        return tuple(self._stand)

    @property
    def adressbuch(self) -> Adressbuch:
        """Das Adressbuch (nur Namen und SHA sind für Protokolle bestimmt)."""
        return self._adressbuch

    @property
    def empfaenger_namen(self) -> tuple[str, ...]:
        """Namen der aktuell gewählten Empfänger (Wahl gilt je Sitzung, nie gespeichert)."""
        with self._sperre:
            return tuple(e.name for e in self._gewaehlt)

    @property
    def ueberlauf(self) -> int:
        """Anzahl wegen voller Warteschlange verworfener Nachrichten (je Kanal gezählt)."""
        with self._sperre:
            return self._ueberlauf

    @property
    def interne_fehler(self) -> int:
        """Anzahl abgefangener unerwarteter Fehler in :meth:`melde` und den Workern."""
        with self._sperre:
            return self._interne_fehler

    @property
    def ausstehend(self) -> int:
        """Anzahl der eingereihten, noch nicht bearbeiteten Nachrichten (je Kanal gezählt)."""
        with self._offen_bedingung:
            return max(self._offen, 0)

    @property
    def haengende_kanaele(self) -> tuple[str, ...]:
        """Kanäle, deren letzter Aufruf nach der Frist noch nicht zurückgekehrt ist."""
        return tuple(
            name
            for name, s in self._stand.items()
            if s.haengender_versuch is not None and not s.haengender_versuch.fertig.is_set()
        )

    def setze_rueckruf(self, rueckruf: Callable[[Zustellung], None] | None) -> None:
        """Setzt die Funktion, die jede fertige Zustellung im Worker-Thread erhält."""
        self._rueckruf = rueckruf

    def waehle(self, *namen: str) -> None:
        """Wählt die Empfänger dieser Sitzung (ersetzt die bisherige Wahl).

        Raises
        ------
        ValueError
            Bei einem Namen, der nicht im Adressbuch steht (keine freie Adresseneingabe); die
            bisherige Wahl bleibt dann unverändert.
        """
        wahl = self._adressbuch.empfaenger(namen)
        with self._sperre:
            self._gewaehlt = wahl

    def waehle_standard(self) -> None:
        """Wählt die Standardempfänger des Adressbuchs."""
        self.waehle(*self._adressbuch.standard)

    def waehle_keine(self) -> None:
        """Schaltet die Benachrichtigung dieser Sitzung aus (keine Empfänger)."""
        with self._sperre:
            self._gewaehlt = ()

    @property
    def standard_namen(self) -> tuple[str, ...]:
        """Namen des (gespeicherten) Standards des Adressbuchs."""
        return self._adressbuch.standard

    def speichere_standard(self) -> None:
        """Speichert die aktuell gewählten Empfängernamen als Standard in der Adressbuchdatei.

        Nur auf ausdrücklichen Aufruf (nie von :meth:`waehle` o. Ä.); nur Namen, nie Adressen.
        Bei geänderter Datei (SHA-256) wird nicht geschrieben, siehe
        :func:`~.adressbuch.speichere_standard`. Läuft im Thread des Aufrufers, nie im
        Geräte-Thread, und berührt Warteschlangen und Worker nicht. Bei Erfolg gelten der neue
        Standard und der neue SHA-256 auch im Speicher.

        Raises
        ------
        AdressbuchFehler
            Wenn das Adressbuch nicht aus einer Datei stammt oder das Speichern scheitert
            (Text ohne Adresse); die Sitzungswahl bleibt in jedem Fall unverändert.
        """
        with self._speicher_sperre:
            buch = self._adressbuch
            if buch.pfad is None or buch.sha256 is None:
                raise AdressbuchFehler(
                    "Standard nicht gespeichert: Adressbuch stammt nicht aus einer Datei"
                )
            namen = self.empfaenger_namen
            neue_sha = speichere_standard(buch.pfad, namen, erwartet_sha256=buch.sha256)
            self._adressbuch = dataclasses.replace(buch, standard=namen, sha256=neue_sha)

    def protokoll_info(self) -> dict[str, object]:
        """Angaben für das Messprotokoll: Kanäle, Empfängernamen, SHA-256 (nie Adressen)."""
        return {
            "kanaele": list(self.kanalnamen),
            "empfaenger": list(self.empfaenger_namen),
            "adressbuch_sha256": self._adressbuch.sha256,
            "frist_s": self._frist_s,
        }

    def zustellungen(self) -> tuple[Zustellung, ...]:
        """Die letzten Zustellungen (nur lesen), älteste zuerst."""
        with self._sperre:
            return tuple(self._historie)

    # --- Melden (Geräte-Thread) --------------------------------------------------------------

    def melde(
        self, anlass: Anlass, messungsname: str | None = None, durchgang: str = ""
    ) -> int | None:
        """Reiht eine Nachricht für alle Kanäle ein, ohne zu blockieren.

        Parameters
        ----------
        anlass : Anlass
            Grund.
        messungsname : str, optional
            Name der betroffenen Messung.
        durchgang : str
            Name des Durchgangs.

        Returns
        -------
        int or None
            Nummer der Nachricht; ``None``, wenn nichts eingereiht wurde (keine Empfänger,
            geschlossen oder interner Fehler). Wirft nie.
        """
        try:  # Der Geräte-Thread darf durch die Benachrichtigung nie gestört werden.
            with self._sperre:
                if self._geschlossen or not self._gewaehlt:
                    return None
                self._nummer += 1
                nummer = self._nummer
                empfaenger = self._gewaehlt
            nachricht = Nachricht(
                anlass=anlass,
                messungsname=messungsname,
                durchgang=durchgang,
                zeitpunkt=self._uhr.jetzt(),
            )
            arbeit = _Arbeit(nachricht, nummer, empfaenger)
            for stand in self._stand.values():
                self._reihe_ein(stand, arbeit)
            return nummer
        except Exception:
            with self._sperre:
                self._interne_fehler += 1
            return None

    def _reihe_ein(self, stand: _KanalStand, arbeit: _Arbeit) -> None:
        with self._offen_bedingung:
            self._offen += 1
        try:
            stand.arbeit.put_nowait(arbeit)
        except queue.Full:
            self._erledigt()
            with self._sperre:
                self._ueberlauf += 1
            for e in arbeit.empfaenger:
                self._merke(
                    self._ergebnis(
                        arbeit,
                        stand.kanal.name,
                        e,
                        ZustellStatus.VERWORFEN,
                        0.0,
                        "Warteschlange voll",
                    ),
                    melden=False,
                )
            return
        self._starte_worker(stand)

    def _starte_worker(self, stand: _KanalStand) -> None:
        with self._sperre:
            if stand.thread is not None:
                return
            stand.thread = threading.Thread(
                target=self._arbeite,
                args=(stand,),
                name=f"ldv-benachrichtigung-{stand.kanal.name}",
                daemon=True,
            )
            stand.thread.start()

    # --- Worker -------------------------------------------------------------------------------

    def _arbeite(self, stand: _KanalStand) -> None:
        while True:
            try:
                arbeit = stand.arbeit.get(timeout=_TAKT_S)
            except queue.Empty:
                with self._sperre:
                    if self._geschlossen:
                        return
                continue
            try:
                for empfaenger in arbeit.empfaenger:
                    self._merke(self._stelle_zu(stand, arbeit, empfaenger))
            except Exception:  # Worker darf nicht sterben (sonst blieben Nachrichten liegen)
                with self._sperre:
                    self._interne_fehler += 1
            finally:
                self._erledigt()

    def _erledigt(self) -> None:
        with self._offen_bedingung:
            self._offen -= 1
            self._offen_bedingung.notify_all()

    def _ergebnis(
        self,
        arbeit: _Arbeit,
        kanal: str,
        empfaenger: Empfaenger,
        status: ZustellStatus,
        dauer_s: float,
        detail: str = "",
    ) -> Zustellung:
        return Zustellung(
            nummer=arbeit.nummer,
            anlass=arbeit.nachricht.anlass,
            kanal=kanal,
            empfaenger=empfaenger.name,
            status=status,
            zeitpunkt=self._uhr.jetzt(),
            dauer_s=dauer_s,
            detail=detail,
        )

    def _stelle_zu(self, stand: _KanalStand, arbeit: _Arbeit, empfaenger: Empfaenger) -> Zustellung:
        name = stand.kanal.name
        if self._abbruch.is_set():
            return self._ergebnis(
                arbeit, name, empfaenger, ZustellStatus.VERWORFEN, 0.0, "Sitzung beendet"
            )
        alt = stand.haengender_versuch
        if alt is not None:
            if not alt.fertig.is_set():
                return self._ergebnis(
                    arbeit, name, empfaenger, ZustellStatus.VERWORFEN, 0.0, "Kanal hängt"
                )
            stand.haengender_versuch = None  # Rückkehr: der Kanal wird wieder benutzt
        versuch = _Versuch()
        geheimnisse = tuple(empfaenger.kennungen.values())

        def ziel() -> None:
            try:
                stand.kanal.sende(arbeit.nachricht, empfaenger)
            except Exception as fehler:  # jeder Kanalfehler ist ein Ergebnis, kein Absturz
                text = bereinige_ausnahmetext(str(fehler), geheimnisse)
                if type(fehler).__name__ != "ZustellFehler":
                    text = f"{type(fehler).__name__}: {text}"
                versuch.fehler = text
            finally:
                versuch.fertig.set()

        beginn = time.monotonic()
        threading.Thread(target=ziel, name=f"ldv-versand-{name}", daemon=True).start()
        ende = beginn + self._frist_s
        while not versuch.fertig.wait(_TAKT_S):
            if time.monotonic() >= ende or self._abbruch.is_set():
                stand.haengender_versuch = versuch
                grund = (
                    "bei Sitzungsende nicht abgewartet"
                    if self._abbruch.is_set()
                    else f"keine Antwort nach {self._frist_s:g} s, Kanal gilt als hängend"
                )
                return self._ergebnis(
                    arbeit,
                    name,
                    empfaenger,
                    ZustellStatus.ZEITLIMIT,
                    time.monotonic() - beginn,
                    grund,
                )
        dauer = time.monotonic() - beginn
        if versuch.fehler is not None:
            return self._ergebnis(
                arbeit, name, empfaenger, ZustellStatus.FEHLER, dauer, versuch.fehler
            )
        return self._ergebnis(arbeit, name, empfaenger, ZustellStatus.UEBERGEBEN, dauer)

    def _merke(self, zustellung: Zustellung, *, melden: bool = True) -> None:
        with self._sperre:
            self._historie.append(zustellung)
            rueckruf = self._rueckruf
        if melden and rueckruf is not None:
            try:
                rueckruf(zustellung)
            except Exception:  # der Rückruf (Sitzung) darf den Worker nicht stoppen
                with self._sperre:
                    self._interne_fehler += 1

    # --- Warten und Schließen -------------------------------------------------------------------

    def warte_leer(self, timeout_s: float) -> bool:
        """Wartet, bis alle eingereihten Nachrichten bearbeitet sind (Tests, Testnachricht).

        Returns
        -------
        bool
            ``True``, wenn nichts mehr aussteht.
        """
        with self._offen_bedingung:
            return self._offen_bedingung.wait_for(lambda: self._offen <= 0, timeout=timeout_s)

    def schliesse(self, timeout_s: float | None = None) -> int:
        """Nimmt keine Nachrichten mehr an und wartet höchstens ``timeout_s`` auf die ausstehenden.

        Nach Ablauf werden die übrigen Nachrichten verworfen (``VERWORFEN``) und laufende
        Übergaben nicht mehr abgewartet. Die Gesamtwartezeit kann ``timeout_s`` um bis zu etwa
        0,2 s überschreiten (Wartetakt der Worker). Mehrfaches Aufrufen ist unschädlich.

        Parameters
        ----------
        timeout_s : float, optional
            Höchstwartezeit in s (Standard: ``frist_s``).

        Returns
        -------
        int
            Anzahl der Nachrichten (je Kanal), die nicht mehr bearbeitet werden konnten.
        """
        with self._sperre:
            self._geschlossen = True
        if not self.warte_leer(self._frist_s if timeout_s is None else timeout_s):
            self._abbruch.set()
            self.warte_leer(2 * _TAKT_S + 0.1)  # Worker leeren die Reste als VERWORFEN
        with self._offen_bedingung:
            return max(self._offen, 0)
