"""Folgebilder der Animation (``animation_folgebild``): pixelgleich zum vollständigen Zeichnen.

Befund Messrechner 2026-11-23: Die Wiedergabe zeichnete je Bild alles neu und ruckelte. Verglichen
wird der Pixelpuffer des Canvas nach dem Folgebild mit dem vollständigen Zeichnen ohne
:class:`Bildspeicher` (dem früheren Weg), exakt.
"""

from __future__ import annotations

import math
from typing import Any

import matplotlib
import numpy as np
import pytest
from dar_animation_hilfen import lange_platte
from pytestqt.qtbot import QtBot
from test_gui_animationsflaeche import Uhr

from ldv_automation.darstellung.animation3d import AnimationsOptionen
from ldv_automation.darstellung.stil import THESIS_STIL
from ldv_automation.gui.animation_steuerung import Ereignis, Stufe
from ldv_automation.gui.animationsflaeche import AnimationsFlaeche

pytestmark = pytest.mark.gui

DATEN = lange_platte(2.25, 9, 5)
WINKEL_GRAD = (0.0, 0.1, 9.9, 33.3, 90.0, 181.0, 359.9)  # auch andere Textlängen


def _flaeche(
    qtbot: QtBot, groesse: tuple[int, int] = (980, 560), stufe: Stufe | None = None, **opt: Any
) -> AnimationsFlaeche:
    weitere: dict[str, Any] = {} if stufe is None else {"stufe": stufe}
    f = AnimationsFlaeche(THESIS_STIL, zeit=Uhr(), blick_vorgabe="iso", **weitere)
    qtbot.addWidget(f)
    f.resize(*groesse)
    f.show()
    qtbot.waitExposed(f)
    f.zeichne(DATEN, AnimationsOptionen(**{"punktlabels": True, **opt}))
    return f


def _pixel(f: AnimationsFlaeche) -> Any:
    return np.array(f.canvas.buffer_rgba())  # type: ignore[no-untyped-call]


def _voll(f: AnimationsFlaeche) -> Any:
    """Pixel des früheren Wegs: alles in einem Durchgang, ohne Bildspeicher."""
    canvas: Any = f.canvas
    canvas.setze_animation(None)
    canvas.draw()
    bild = _pixel(f)
    f.canvas.setze_animation(f.zeichnung)
    return bild


@pytest.mark.parametrize("hinting", ["force_autohint", "no_hinting"])
@pytest.mark.parametrize("groesse", [(980, 560), (701, 353)])
@pytest.mark.parametrize("ereignis", [Ereignis.WIEDERGABE, Ereignis.STAND])
def test_folgebild_pixelgleich(
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    ereignis: Ereignis,
    groesse: tuple[int, int],
    hinting: str,
) -> None:
    monkeypatch.setitem(matplotlib.rcParams, "text.hinting", hinting)
    f = _flaeche(qtbot, groesse)
    f._zeige(ereignis, sofort=True)  # Hintergrund für dieses Ereignis
    gezaehlt: list[bool] = []
    original = f.canvas.zeichne_folgebild

    def folgebild() -> bool:
        gezaehlt.append(original())
        return gezaehlt[-1]

    monkeypatch.setattr(f.canvas, "zeichne_folgebild", folgebild)
    folge = []
    for grad in WINKEL_GRAD:
        f.uhr.setze_theta_grad(grad)
        f._zeige(ereignis, sofort=True)
        folge.append(_pixel(f))
    assert gezaehlt == [True] * len(WINKEL_GRAD)  # nie vollständig gezeichnet
    for grad, bild in zip(WINKEL_GRAD, folge, strict=True):
        f.uhr.setze_theta_grad(grad)
        f._zeige(ereignis, sofort=True)
        assert np.array_equal(bild, _voll(f)), grad
    assert not np.array_equal(folge[0], folge[4])  # die Punkte haben sich bewegt


@pytest.mark.parametrize("farbe", ["auslenkung", "betrag"])
def test_ablauf_mit_blick_zoom_groesse_und_ueberhoehung_bleibt_pixelgleich(
    qtbot: QtBot, farbe: str
) -> None:
    f = _flaeche(qtbot, farbe=farbe)

    def pruefe(anlass: str) -> None:
        f.uhr.setze_theta_grad(f.uhr.theta_grad + 41.0)
        f._zeige(Ereignis.STAND, sofort=True)
        assert np.array_equal(_pixel(f), _voll(f)), anlass

    pruefe("Start")
    f.setze_blick_vorgabe("xz")
    pruefe("Blick")
    f._blick.zoomen(3)
    f._nach_blickaenderung(Ereignis.STAND)
    pruefe("Zoom")
    f.aktualisiere(AnimationsOptionen(punktlabels=True, farbe=farbe, ueberhoehung=0.05))  # type: ignore[arg-type]
    pruefe("Überhöhung")
    f.resize(720, 400)
    f._neuzeichnen_timer.stop()
    f._neuzeichnen()
    pruefe("Größe")


def test_skelett_steht_nie_im_hintergrund(qtbot: QtBot) -> None:
    """L2: Skelett beim Drehen; zurück zum alten Blick darf kein altes Pixelbild erscheinen."""
    f = _flaeche(qtbot, stufe=Stufe.L2)
    vorher = _pixel(f)
    f._zieht = True
    f._zeige_skelett()
    canvas: Any = f.canvas
    canvas.draw()
    assert not np.array_equal(_pixel(f), vorher)
    f._ziehen_abbrechen(zeichnen=True)  # derselbe Blick und Winkel wie vorher
    assert np.array_equal(_pixel(f), vorher)


def test_wiedergabe_nutzt_folgebilder_und_ein_fehler_haelt_an(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    f = _flaeche(qtbot)
    voll: list[int] = []
    original: Any = f.canvas.draw

    def zeichne() -> None:
        voll.append(1)
        original()

    monkeypatch.setattr(f.canvas, "draw", zeichne)
    assert f.abspielen()
    for _ in range(6):
        f.takt()
    assert len(voll) <= 1  # höchstens der Wechsel auf vereinfachte Achsen
    fehler: list[str] = []
    f.fehler.connect(fehler.append)

    def kaputt() -> bool:
        raise RuntimeError("Region")

    monkeypatch.setattr(f.canvas, "zeichne_folgebild", kaputt)
    f.takt()
    assert fehler == ["Region"] and not f.laeuft


def test_bewegte_teile_bleiben_fuer_andere_wege_sichtbar(qtbot: QtBot) -> None:
    """``animated`` gilt nur während des Zeichnens (sonst fehlten die Punkte im Export)."""
    f = _flaeche(qtbot)
    assert f.zeichnung is not None
    f.setze_theta_grad(math.degrees(1.0))
    assert not f.zeichnung.marker["punkte"].get_animated()
    assert not f.zeichnung.hilfsobjekte["pflichttext"].get_animated()
