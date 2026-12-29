"""Einstellungen der Oberflächentests: Qt offscreen (vor dem ersten Erzeugen der QApplication)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import matplotlib
import pytest

# Matplotlib liest beim Import eine ``matplotlibrc`` aus dem Arbeitsverzeichnis, ``$MATPLOTLIBRC``,
# dem Benutzerverzeichnis oder (je nach Installation) aus ``/etc``. In einer Container-Umgebung
# stand dort ``figure.dpi: 200`` (statt 100) und ``text.hinting: no_hinting``: alle Plot-Schriften
# erschienen doppelt so groß, die Achse in Ansicht 3 bei 1366 x 768 war nur 113 statt mindestens
# 160 px hoch, bei 1100 x 680 scheiterte constrained_layout (Paket K-GUI6). Die Oberfläche setzt
# ``figure.dpi`` nicht selbst; am Messrechner gilt der Matplotlib-Standard. Die Oberflächentests
# laufen deshalb immer mit den eingebauten Standardwerten, nie mit denen einer Rechnerdatei.
# Achtung: pytest importiert beim Sammeln alle ``conftest.py`` der Sitzung, dieser Aufruf gilt also
# für die **ganze Testsitzung** (auch ``tests/darstellung``), nicht nur für die Oberflächentests;
# wer die Darstellung unter einer fremden ``matplotlibrc`` prüfen will, startet sie getrennt.
matplotlib.rcdefaults()


@pytest.fixture(autouse=True)
def _einstellungen_temporaer(request, tmp_path, monkeypatch):  # type: ignore[no-untyped-def]
    """Lenkt die INI-Datei des Reiters „Auswerten“ in ein Temp-Verzeichnis (nie die des Nutzers)."""
    if request.node.get_closest_marker("gui") is None:
        return
    from ldv_automation.gui import einstellungen_auswerten

    monkeypatch.setattr(
        einstellungen_auswerten, "standard_pfad", lambda: str(tmp_path / "auswerten_test.ini")
    )


@pytest.fixture
def baue(qtbot, monkeypatch):  # type: ignore[no-untyped-def]
    """Baut ein ``Hauptfenster`` mit Reiter „Auswerten“ (Aufträge über Attrappen, kein Prozess).

    ``baue(ausfuehrer=None, *, sitzung=None, aktiv=True)`` liefert ``(fenster, protokoll)``;
    ``protokoll`` ersetzt ``lese_job`` und ``pruef_job`` (synthetische Datei, Fehler wählbar),
    ``ausfuehrer`` ist ein ``DirektAusfuehrer``, wenn nichts angegeben ist. Qt-Importe stehen in
    der Fixture, damit der Standardlauf (ohne Qt-Bibliotheken) diese Datei laden kann.
    """
    from gui_ausw_hilfen import DirektAusfuehrer, Protokoll
    from gui_hilfen import AttrappenSitzung, bild
    from PySide6.QtWidgets import QApplication

    from ldv_automation.gui import auswerten_reiter, stil
    from ldv_automation.gui.hauptfenster import Hauptfenster

    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    erzeugt = []
    protokoll = Protokoll()
    monkeypatch.setattr(auswerten_reiter, "lese_job", protokoll.lese_job)
    monkeypatch.setattr(auswerten_reiter, "pruef_job", protokoll.pruef_job)
    monkeypatch.setattr(auswerten_reiter, "export_job", protokoll.export_job)

    def bau(ausfuehrer=None, *, sitzung=None, aktiv=True):  # type: ignore[no-untyped-def]
        w = Hauptfenster(
            sitzung or AttrappenSitzung(bild()),
            takt_ms=None,
            ausfuehrer=ausfuehrer if ausfuehrer is not None else DirektAusfuehrer(),
        )
        monkeypatch.setattr(w, "_fuehre_aus", lambda _dialog: 0)  # kein modaler Dialog
        qtbot.addWidget(w)
        w.resize(1366, 768)
        w.show()
        qtbot.waitExposed(w)
        if aktiv:
            w.reiter.setCurrentIndex(1)
            QApplication.processEvents()  # Layout zeigt später angelegte Kinder verzögert
        erzeugt.append(w)
        return w, protokoll

    yield bau
    for w in erzeugt:
        w._timer.stop()
        if w.auswerten is not None:
            w.auswerten.beende()


def pytest_configure(config):  # type: ignore[no-untyped-def]
    """``PaarCache`` ohne ``annahmen`` für eine Messdatei warnt (FG-08, KORR-GUI-2 Befund 6).

    Im Code der Oberfläche (``ldv_automation.gui``) ist sie ein Fehler: vergisst ein Aufrufer
    ``Geladen.annahmen``, schlagen die Tests an. Die Testdaten der Oberfläche (``synth_geladen``)
    tragen deshalb Annahmen. Der allgemeine Fehlerfilter steht in ``pyproject.toml`` und gilt für
    allen Testcode; Module, die den Cache bewusst ohne Annahmen bauen, schalten die Warnung
    selbst per ``pytestmark`` aus (nicht sitzungsweit hier, sonst wirkte der Filter in
    anderen Ordnern nicht, sobald ``tests/gui`` mit eingesammelt wird).
    """
    meldung = "PaarCache für eine Messdatei"
    config.addinivalue_line("filterwarnings", rf"error:{meldung}:UserWarning:ldv_automation\.gui")
