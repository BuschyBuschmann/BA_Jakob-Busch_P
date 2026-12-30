"""Importrichtungen der Paketschichten (U1-6).

Die Prüfung liest die Importe per ``ast`` und braucht keine zusätzliche Abhängigkeit.
Regeln (Plan P2, Abschnitt 1)::

    gui -> sitzung -> ablauf -> (domaene, geraet.schnittstelle, protokoll, persistenz)
    geraet.simulator / geraet.com -> geraet.schnittstelle -> domaene

Zusätzlich darf pywin32 nur in ``geraet/com/pywin32_bindung.py`` und
``benachrichtigung/outlook.py`` vorkommen.

Benachrichtigung (R-025, Paket A6): ``benachrichtigung`` importiert nichts aus dem übrigen Paket
und nur die Standardbibliothek (pywin32 nur in ``outlook.py``); ``ablauf`` und ``sitzung`` dürfen
es importieren.

Die Auswertung (``auswertung``, Paket W5-1) ist Qt-frei und importiert nur NumPy, ``olefile``
(der .svd-Leser liegt seit P-AUSW T1.1 im Paket), die Standardbibliothek und
``protokoll.version`` (Git-Hash im Export).

Auswertungsoberfläche (P-AUSW T1.1, ADR-020/ADR-021)::

    gui -> (auswertung, darstellung, hintergrund)
    darstellung -> auswertung      (nur NumPy und matplotlib ohne pyplot, pylab, Qt-Backends)
    hintergrund -> (nichts)        (nur Standardbibliothek, läuft im Worker-Prozess)
    bericht -> (auswertung, darstellung, protokoll.version)   (R-074; kein pyplot, Qt, IPython)

``darstellung`` und ``hintergrund`` sind noch nicht (alle) angelegt; die Regeln gelten, sobald
die Module existieren, und sind an synthetischen Bäumen geprüft.
"""

import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

import ldv_automation

PAKET = "ldv_automation"
SRC = Path(ldv_automation.__file__).resolve().parent

D = f"{PAKET}.domaene"
S = f"{PAKET}.geraet.schnittstelle"
SIM = f"{PAKET}.geraet.simulator"
COM = f"{PAKET}.geraet.com"
AB = f"{PAKET}.ablauf"
PR = f"{PAKET}.protokoll"
PE = f"{PAKET}.persistenz"
SI = f"{PAKET}.sitzung"
GUI = f"{PAKET}.gui"
AW = f"{PAKET}.auswertung"
DAR = f"{PAKET}.darstellung"
HG = f"{PAKET}.hintergrund"
BE = f"{PAKET}.bericht"
VERSION = f"{PAKET}.protokoll.version"
SP = f"{PAKET}.sperre"
ZB = f"{PAKET}.zusammenbau"
SK = f"{PAKET}.skript"
KF = f"{PAKET}.konfig"
AU = f"{PAKET}.ausgabe"  # robuste Textausgabe der Startwege; importiert nichts aus dem Paket
BN = f"{PAKET}.benachrichtigung"
PP = f"{PAKET}.psv_prozesse"

#: Externe Pakete, die ``auswertung`` außer der Standardbibliothek importieren darf.
#: ``olefile``: der .svd-Leser (``svd_lesen``) liegt seit P-AUSW T1.1 im Paket.
AUSWERTUNG_EXTERN = ("numpy", "olefile")

#: Externe Pakete von ``darstellung`` (Zeichenfunktionen, UI-18: ohne Qt, ohne pyplot).
#: ``mpl_toolkits``: ``mplot3d`` (``Axes3D``) der 3D-Animation (ADR-029, UI-33). Es liegt im selben
#: Wheel wie ``matplotlib`` (keine neue Abhängigkeit), importiert weder ``pyplot`` noch Qt.
DARSTELLUNG_EXTERN = ("numpy", "matplotlib", "mpl_toolkits")

#: In ``darstellung`` verbotene Module trotz erlaubtem ``matplotlib`` (Namens-Präfix je
#: Pfadglied): globaler pyplot-Zustand, Qt-Backends, Qt-Pakete.
DARSTELLUNG_VERBOTEN = re.compile(r"^(pyplot|pylab|backend_qt\w*|PySide\d*|PyQt\d*|shiboken\d*)$")

# Modulpräfix -> erlaubte interne Importziele (Präfixe). Das längste passende Präfix gilt.
REGELN: dict[str, tuple[str, ...]] = {
    D: (D,),
    f"{PAKET}.geraet": (D, f"{PAKET}.geraet"),
    S: (D, S),
    SIM: (D, S, SIM),
    COM: (D, S, COM),
    PR: (D, S, PR),
    PE: (D, PE),
    AB: (D, S, PR, PE, AB, BN),
    SI: (D, S, f"{PAKET}.geraet", AB, PR, PE, SI, SP, BN, PP),
    # Auswertungsoberfläche (P-AUSW): zusätzlich Auswertung, Zeichenfunktionen, Hintergrund.
    GUI: (D, SI, GUI, AW, DAR, HG, BE),
    # Einstieg = Kompositionswurzel: setzt Simulator bzw. COM-Adapter für die Sitzung
    # zusammen (die Sitzung hat keine eigene Gerätefabrik), U4.
    # Selbsttest (U5): simulierte Zeit (ablauf.uhr.Testuhr), Domäne für die Testeinträge,
    # Ablage- und Protokollkonstanten für die Prüfung der Ergebnisse.
    f"{PAKET}.__main__": (SI, GUI, S, SIM, COM, AB, D, PR, KF, ZB, SP, BN, AU, BE),
    AU: (),
    # Gerätezusammenbau (SK-2): seit dem Umzug aus ``__main__`` gemeinsame Kompositionswurzel von
    # Oberfläche und Skriptschnittstelle; als einziges Modul neben ``__main__`` mit Simulator/COM.
    # R-024 (A8-1): zusammenbau darf als Kompositionswurzel genau den .svd-Kopfleser der
    # Auswertung und den Datentyp des Achsenabgleichs importieren, um sie in die Sitzung
    # einzusetzen; ``ablauf`` selbst bleibt frei von ``auswertung``.
    ZB: (SI, S, SIM, COM, KF, BN, PP, f"{AW}.svd_lesen", f"{AB}.achsenabgleich"),
    # Skriptschnittstelle (SK-2, R-080): dünne Hülle über die Sitzung; kein gui, kein direkter
    # Gerätezugriff (Simulator/COM nur über ``zusammenbau``), Sperre über ``sperre``.
    SK: (SI, D, AB, PR, ZB, KF, SP, BN),
    # Betriebssperre (SK-2): nur Standardbibliothek.
    SP: (SP,),
    # Konfigurationsdatei (K-U5): Werte für Steuerung (ablauf) und COM-Adapter (Lademaske
    # nur über die Richtlinie in geraet.com).
    KF: (AB, COM, S, D, KF, PP),
    # Auswertung (W5-1): nur eigene Module und der Git-Hash für den Export.
    AW: (AW, VERSION),
    # Zeichenfunktionen (P-AUSW T2): Daten aus der Auswertung, kein gui, kein hintergrund.
    DAR: (DAR, AW),
    # Jupyter-Bericht (R-074): Auswertung, Zeichenfunktionen, Version; keine Sitzung, kein gui.
    BE: (BE, AW, DAR, VERSION),
    # PSV-Prozesserkennung (R-002, B3a): nur Standardbibliothek, importiert nichts aus dem Paket.
    PP: (PP,),
    # Benachrichtigung (R-025): nur Standardbibliothek und eigene Module; kein ablauf, kein gui.
    BN: (BN,),
    # Hintergrundprozess (P-AUSW T1.4): importiert nichts aus dem Paket; die Aufträge
    # (``auswertung.jobs``) werden ihm als Funktionen übergeben.
    HG: (HG,),
}

PYWIN32_ERLAUBT = ("geraet/com/pywin32_bindung.py", "benachrichtigung/outlook.py")
PYWIN32_NAMEN = ("win32", "pythoncom", "pywintypes", "pythonwin")


def _modulname(datei: Path, wurzel: Path) -> str:
    teile = list(datei.relative_to(wurzel.parent).with_suffix("").parts)
    if teile[-1] == "__init__":
        teile.pop()
    return ".".join(teile)


def _importierte_module(baum: ast.AST, modul: str, ist_paket: bool) -> list[str]:
    """Alle importierten Modulnamen, relative Importe aufgelöst."""
    basis = modul.split(".") if ist_paket else modul.split(".")[:-1]
    ergebnis: list[str] = []
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Import):
            ergebnis.extend(a.name for a in knoten.names)
        elif isinstance(knoten, ast.ImportFrom):
            if knoten.level:
                ziel = basis[: len(basis) - (knoten.level - 1)]
                name = ".".join([*ziel, *([knoten.module] if knoten.module else [])])
            else:
                name = knoten.module or ""
            ergebnis.append(name)
            # "from paket import untermodul" kann ein Untermodul meinen
            ergebnis.extend(f"{name}.{a.name}" for a in knoten.names)
        elif (
            isinstance(knoten, ast.Call)
            and isinstance(knoten.func, ast.Attribute | ast.Name)
            and getattr(knoten.func, "attr", getattr(knoten.func, "id", ""))
            in ("import_module", "__import__")
            and knoten.args
            and isinstance(knoten.args[0], ast.Constant)
            and isinstance(knoten.args[0].value, str)
        ):
            ergebnis.append(knoten.args[0].value)
    return ergebnis


def _regel(modul: str) -> tuple[str, ...] | None:
    passend = [p for p in REGELN if modul == p or modul.startswith(p + ".")]
    return REGELN[max(passend, key=len)] if passend else None


def finde_verstoesse(wurzel: Path) -> list[str]:
    """Gibt alle Verstöße gegen die Importregeln unterhalb von ``wurzel`` zurück."""
    verstoesse: list[str] = []
    for datei in sorted(wurzel.rglob("*.py")):
        modul = _modulname(datei, wurzel)
        baum = ast.parse(datei.read_text(encoding="utf-8"), filename=str(datei))
        importe = _importierte_module(baum, modul, datei.name == "__init__.py")
        relativ = datei.relative_to(wurzel).as_posix()
        for name in importe:
            if name.split(".")[0].startswith(PYWIN32_NAMEN) and relativ not in PYWIN32_ERLAUBT:
                verstoesse.append(
                    f"{relativ}: pywin32-Import '{name}' außerhalb von {', '.join(PYWIN32_ERLAUBT)}"
                )
        erlaubt = _regel(modul)
        if erlaubt is None:
            continue
        for name in importe:
            if not (name == PAKET or name.startswith(PAKET + ".")):
                continue
            if name == PAKET:
                continue
            if not any(name == e or name.startswith(e + ".") for e in erlaubt):
                # "from a import b" erzeugt zusätzlich den Kandidaten "a.b"; ein Attribut
                # (kein Modul) darf nicht zum Fehlalarm führen.
                if _ist_attribut_import(name, wurzel):
                    continue
                verstoesse.append(f"{relativ}: verbotener Import '{name}'")
    return verstoesse


def _ist_attribut_import(name: str, wurzel: Path) -> bool:
    """``True``, wenn ``name`` kein Modul/Paket unter ``wurzel`` ist (also ein Attribut)."""
    teile = name.split(".")[1:]
    pfad = wurzel.joinpath(*teile)
    return not (pfad.with_suffix(".py").is_file() or (pfad / "__init__.py").is_file())


def test_u1_6_echter_quellbaum_hat_keine_verstoesse() -> None:
    assert finde_verstoesse(SRC) == []


def _baum(tmp_path: Path, dateien: dict[str, str]) -> Path:
    wurzel = tmp_path / PAKET
    for rel, inhalt in dateien.items():
        pfad = wurzel / rel
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(inhalt, encoding="utf-8")
    return wurzel


@pytest.mark.parametrize(
    ("datei", "inhalt", "teil"),
    [
        ("domaene/x.py", "from ldv_automation.ablauf import steuerung\n", "ablauf"),
        ("domaene/x.py", "import ldv_automation.geraet.schnittstelle\n", "geraet"),
        ("domaene/x.py", "from ldv_automation.geraet import schnittstelle\n", "geraet"),
        ("domaene/x.py", "from ..geraet.schnittstelle import Messgeraet\n", "geraet"),
        ("domaene/x.py", "from .. import ablauf\n", "ablauf"),
        ("domaene/__init__.py", "from ..persistenz import warteschlangendatei\n", "persistenz"),
        ("geraet/schnittstelle.py", "from ldv_automation.geraet import simulator\n", "simulator"),
        ("geraet/simulator.py", "from ldv_automation.ablauf import uhr\n", "ablauf"),
        ("persistenz/p.py", "from ldv_automation.geraet import schnittstelle\n", "geraet"),
        ("gui/g.py", "from ldv_automation.ablauf import steuerung\n", "ablauf"),
        ("domaene/x.py", "import win32com.client\n", "pywin32"),
        ("geraet/simulator.py", "from pythoncom import CoInitialize\n", "pywin32"),
        ("geraet/com/adapter.py", "import win32api\n", "pywin32"),
        ("domaene/x.py", "import importlib\nimportlib.import_module('win32com')\n", "pywin32"),
    ],
)
def test_u1_6_verstoesse_werden_erkannt(tmp_path: Path, datei: str, inhalt: str, teil: str) -> None:
    dateien = {
        "__init__.py": "",
        "domaene/__init__.py": "",
        "geraet/__init__.py": "",
        "geraet/schnittstelle.py": "",
        "geraet/simulator.py": "",
        "ablauf/__init__.py": "",
        "ablauf/steuerung.py": "",
        "ablauf/uhr.py": "",
        "persistenz/__init__.py": "",
        "persistenz/warteschlangendatei.py": "",
        "gui/__init__.py": "",
        "geraet/com/__init__.py": "",
    }
    dateien[datei] = inhalt
    verstoesse = finde_verstoesse(_baum(tmp_path, dateien))
    assert verstoesse, f"kein Verstoß erkannt für {inhalt!r}"
    assert any(teil in v for v in verstoesse)
    assert any(v.startswith(datei) for v in verstoesse)


@pytest.mark.parametrize(
    ("datei", "inhalt"),
    [
        ("domaene/x.py", "from ldv_automation.domaene.eintraege import Messung\nimport json\n"),
        ("domaene/x.py", "from . import eintraege\nfrom .parameter import KATALOG\n"),
        ("geraet/schnittstelle.py", "from ldv_automation.domaene.parameter import ParameterWert\n"),
        ("geraet/simulator.py", "from ldv_automation.geraet.schnittstelle import Messgeraet\n"),
        ("geraet/simulator.py", "from .schnittstelle import Messgeraet\n"),
        ("geraet/com/pywin32_bindung.py", "import win32com.client\nimport pythoncom\n"),
        ("ablauf/steuerung.py", "from ldv_automation.geraet.schnittstelle import Messgeraet\n"),
        ("persistenz/p.py", "from ldv_automation.domaene import Messung\n"),
    ],
)
def test_u1_6_erlaubte_importe_werden_nicht_beanstandet(
    tmp_path: Path, datei: str, inhalt: str
) -> None:
    dateien = {
        "__init__.py": "",
        "domaene/__init__.py": "",
        "domaene/eintraege.py": "",
        "domaene/parameter.py": "",
        "geraet/__init__.py": "",
        "geraet/schnittstelle.py": "",
        "geraet/com/__init__.py": "",
    }
    dateien[datei] = inhalt
    assert finde_verstoesse(_baum(tmp_path, dateien)) == []


_BAUM_ACHSE = {
    "__init__.py": "",
    "ablauf/__init__.py": "",
    "ablauf/achsenabgleich.py": "",
    "ablauf/steuerung.py": "",
    "auswertung/__init__.py": "",
    "auswertung/svd_lesen.py": "",
    "auswertung/export.py": "",
    "sitzung.py": "",
    "skript.py": "",
    "zusammenbau.py": "",
}


@pytest.mark.parametrize(
    ("datei", "inhalt"),
    [
        ("ablauf/steuerung.py", "from ldv_automation.auswertung.svd_lesen import lese_fft_kopf\n"),
        ("ablauf/steuerung.py", "import ldv_automation.auswertung.svd_lesen\n"),
        ("ablauf/achsenabgleich.py", "from ldv_automation.auswertung import svd_lesen\n"),
        ("sitzung.py", "from ldv_automation.auswertung.svd_lesen import lese_fft_kopf\n"),
        ("skript.py", "from ldv_automation.auswertung.svd_lesen import lese_fft_kopf\n"),
        # Die Erlaubnis für zusammenbau ist eng: nur der Kopfleser, nicht die ganze Auswertung.
        ("zusammenbau.py", "from ldv_automation.auswertung.export import sha256_datei\n"),
        ("zusammenbau.py", "from ldv_automation.auswertung import svd_lesen\n"),
    ],
)
def test_a8_auswertung_nur_ueber_den_zusammenbau_und_nur_der_kopfleser(
    tmp_path: Path, datei: str, inhalt: str
) -> None:
    dateien = dict(_BAUM_ACHSE)
    dateien[datei] = inhalt
    verstoesse = finde_verstoesse(_baum(tmp_path, dateien))
    assert any(v.startswith(datei) and "auswertung" in v for v in verstoesse)


def test_a8_zusammenbau_darf_kopfleser_und_achsenabgleich_importieren(tmp_path: Path) -> None:
    dateien = dict(_BAUM_ACHSE)
    dateien["zusammenbau.py"] = (
        "from ldv_automation.ablauf.achsenabgleich import DateiAchse\n"
        "from ldv_automation.auswertung.svd_lesen import lese_fft_kopf\n"
    )
    assert finde_verstoesse(_baum(tmp_path, dateien)) == []


def externe_verstoesse_auswertung(wurzel: Path) -> list[str]:
    """Importe in ``auswertung`` außerhalb von Standardbibliothek, NumPy und Paket."""
    verstoesse: list[str] = []
    for datei in sorted((wurzel / "auswertung").rglob("*.py")):
        modul = _modulname(datei, wurzel)
        baum = ast.parse(datei.read_text(encoding="utf-8"), filename=str(datei))
        for name in _importierte_module(baum, modul, datei.name == "__init__.py"):
            oben = name.split(".")[0]
            if oben in (PAKET, "__future__") or oben in sys.stdlib_module_names:
                continue
            if oben in AUSWERTUNG_EXTERN:
                continue
            verstoesse.append(f"{datei.relative_to(wurzel).as_posix()}: Import '{name}'")
    return verstoesse


def test_w5_auswertung_importiert_nur_numpy_stdlib_und_version() -> None:
    assert (SRC / "auswertung").is_dir()
    assert externe_verstoesse_auswertung(SRC) == []


@pytest.mark.parametrize(
    ("inhalt", "teil"),
    [
        ("from PySide6 import QtCore\n", "PySide6"),
        ("import scipy.signal\n", "scipy"),
        ("import matplotlib.pyplot as plt\n", "matplotlib"),
    ],
)
def test_w5_auswertung_externe_importe_werden_erkannt(
    tmp_path: Path, inhalt: str, teil: str
) -> None:
    wurzel = _baum(
        tmp_path, {"__init__.py": "", "auswertung/__init__.py": "", "auswertung/x.py": inhalt}
    )
    assert any(teil in v for v in externe_verstoesse_auswertung(wurzel))


@pytest.mark.parametrize(
    ("inhalt", "erlaubt"),
    [
        ("from ldv_automation.protokoll.version import ermittle_build_info\n", True),
        ("from ..protokoll.version import BuildInfo\n", True),
        ("from . import daten\n", True),
        ("from ldv_automation.protokoll import ablage\n", False),
        ("from ldv_automation.domaene import eintraege\n", False),
        ("from ldv_automation.gui import anzeige\n", False),
        ("from ..sitzung import Sitzung\n", False),
    ],
)
def test_w5_auswertung_interne_importe(tmp_path: Path, inhalt: str, erlaubt: bool) -> None:
    dateien = {
        "__init__.py": "",
        "auswertung/__init__.py": "",
        "auswertung/daten.py": "",
        "auswertung/x.py": inhalt,
        "protokoll/__init__.py": "",
        "protokoll/version.py": "",
        "protokoll/ablage.py": "",
        "domaene/__init__.py": "",
        "domaene/eintraege.py": "",
        "gui/__init__.py": "",
        "gui/anzeige.py": "",
        "sitzung.py": "",
    }
    assert (finde_verstoesse(_baum(tmp_path, dateien)) == []) is erlaubt


# --- Auswertungsoberfläche (P-AUSW T1.1): darstellung und hintergrund ----------------------


def externe_verstoesse(
    wurzel: Path, ziel: str, erlaubt: tuple[str, ...], verboten: re.Pattern[str] | None = None
) -> list[str]:
    """Importe in ``wurzel/ziel`` (Ordner oder ``.py``-Datei) außerhalb der erlaubten Pakete.

    Erlaubt sind Standardbibliothek, das Paket selbst (interne Regeln: :data:`REGELN`) und
    ``erlaubt``. ``verboten`` trifft auf jedes Pfadglied eines importierten Namens zu und gilt
    auch für sonst erlaubte Pakete (z. B. ``matplotlib.pyplot``).
    """
    pfad = wurzel / ziel
    if pfad.is_dir():
        dateien = sorted(pfad.rglob("*.py"))
    elif pfad.with_suffix(".py").is_file():
        dateien = [pfad.with_suffix(".py")]
    else:
        return []  # Modul noch nicht angelegt: die Regel greift, sobald es existiert
    verstoesse: list[str] = []
    for datei in dateien:
        modul = _modulname(datei, wurzel)
        baum = ast.parse(datei.read_text(encoding="utf-8"), filename=str(datei))
        for name in _importierte_module(baum, modul, datei.name == "__init__.py"):
            teile = name.split(".")
            oben = teile[0]
            stelle = f"{datei.relative_to(wurzel).as_posix()}: Import '{name}'"
            if verboten is not None and any(verboten.match(t) for t in teile):
                verstoesse.append(stelle)
            elif oben in (PAKET, "__future__") or oben in sys.stdlib_module_names:
                continue
            elif oben not in erlaubt:
                verstoesse.append(stelle)
    return verstoesse


def externe_verstoesse_darstellung(wurzel: Path) -> list[str]:
    """``darstellung``: nur NumPy und matplotlib, weder pyplot noch pylab noch Qt."""
    return externe_verstoesse(wurzel, "darstellung", DARSTELLUNG_EXTERN, DARSTELLUNG_VERBOTEN)


def externe_verstoesse_hintergrund(wurzel: Path) -> list[str]:
    """``hintergrund``: nur Standardbibliothek (läuft im Worker, ohne NumPy und Qt)."""
    return externe_verstoesse(wurzel, "hintergrund", ())


def test_ausw_darstellung_und_hintergrund_im_echten_quellbaum_regelkonform() -> None:
    assert externe_verstoesse_darstellung(SRC) == []
    assert externe_verstoesse_hintergrund(SRC) == []


@pytest.mark.parametrize(
    ("inhalt", "teil"),
    [
        ("import matplotlib.pyplot as plt\n", "pyplot"),
        ("from matplotlib import pyplot\n", "pyplot"),
        ("from matplotlib import pylab\n", "pylab"),
        ("from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg\n", "backend_qtagg"),
        ("from matplotlib.backends import backend_qt\n", "backend_qt"),
        ("from PySide6.QtWidgets import QWidget\n", "PySide6"),
        ("import shiboken6\n", "shiboken6"),
        ("import scipy.signal\n", "scipy"),
        ("import olefile\n", "olefile"),
    ],
)
def test_ausw_darstellung_verbotene_externe_importe_werden_erkannt(
    tmp_path: Path, inhalt: str, teil: str
) -> None:
    wurzel = _baum(
        tmp_path, {"__init__.py": "", "darstellung/__init__.py": "", "darstellung/x.py": inhalt}
    )
    verstoesse = externe_verstoesse_darstellung(wurzel)
    assert any(teil in v and v.startswith("darstellung/x.py") for v in verstoesse)


@pytest.mark.parametrize(
    "inhalt",
    [
        "import numpy as np\nfrom matplotlib.figure import Figure\n",
        "from mpl_toolkits.mplot3d import Axes3D\n",
        "from matplotlib.backends.backend_agg import FigureCanvasAgg\n",
        "import matplotlib\nfrom matplotlib.ticker import FuncFormatter\nimport math\n",
        "from ldv_automation.auswertung import daten\n",
    ],
)
def test_ausw_darstellung_erlaubte_externe_importe(tmp_path: Path, inhalt: str) -> None:
    wurzel = _baum(
        tmp_path,
        {
            "__init__.py": "",
            "auswertung/__init__.py": "",
            "auswertung/daten.py": "",
            "darstellung/__init__.py": "",
            "darstellung/x.py": inhalt,
        },
    )
    assert externe_verstoesse_darstellung(wurzel) == []
    assert finde_verstoesse(wurzel) == []


@pytest.mark.parametrize(
    ("datei", "inhalt", "teil"),
    [
        ("darstellung/x.py", "from ldv_automation.gui import tokens\n", "gui"),
        ("darstellung/x.py", "from ldv_automation.hintergrund import Auftrag\n", "hintergrund"),
        ("darstellung/x.py", "from ldv_automation.protokoll import ablage\n", "protokoll"),
        ("darstellung/x.py", "from ..sitzung import Sitzung\n", "sitzung"),
        ("hintergrund.py", "from ldv_automation.auswertung import jobs\n", "auswertung"),
        ("hintergrund.py", "from ldv_automation.gui import tokens\n", "gui"),
        ("auswertung/x.py", "from ldv_automation.darstellung import stil\n", "darstellung"),
        ("auswertung/x.py", "from ldv_automation.hintergrund import Auftrag\n", "hintergrund"),
        ("domaene/x.py", "from ldv_automation.darstellung import stil\n", "darstellung"),
        ("ablauf/x.py", "from ldv_automation.hintergrund import Auftrag\n", "hintergrund"),
    ],
)
def test_ausw_interne_verstoesse_werden_erkannt(
    tmp_path: Path, datei: str, inhalt: str, teil: str
) -> None:
    dateien = {
        "__init__.py": "",
        "auswertung/__init__.py": "",
        "auswertung/jobs.py": "",
        "darstellung/__init__.py": "",
        "darstellung/stil.py": "",
        "domaene/__init__.py": "",
        "ablauf/__init__.py": "",
        "gui/__init__.py": "",
        "gui/tokens.py": "",
        "hintergrund.py": "",
        "protokoll/__init__.py": "",
        "protokoll/ablage.py": "",
        "sitzung.py": "",
    }
    dateien[datei] = inhalt
    verstoesse = finde_verstoesse(_baum(tmp_path, dateien))
    assert any(teil in v and v.startswith(datei) for v in verstoesse), verstoesse


@pytest.mark.parametrize(
    "inhalt",
    [
        "from ldv_automation.auswertung import jobs\n",
        "from ldv_automation.darstellung import stil\n",
        "from ldv_automation.hintergrund import Auftrag\n",
        "from ldv_automation.auswertung.jobs import lese_job\n",
    ],
)
def test_ausw_gui_darf_auswertung_darstellung_hintergrund_importieren(
    tmp_path: Path, inhalt: str
) -> None:
    dateien = {
        "__init__.py": "",
        "auswertung/__init__.py": "",
        "auswertung/jobs.py": "def lese_job(): ...\n",
        "darstellung/__init__.py": "",
        "darstellung/stil.py": "",
        "gui/__init__.py": "",
        "gui/x.py": inhalt,
        "hintergrund.py": "class Auftrag: ...\n",
    }
    assert finde_verstoesse(_baum(tmp_path, dateien)) == []


@pytest.mark.parametrize(
    "inhalt",
    [
        "import numpy\n",
        "import multiprocessing\nimport scipy\n",
        "from ldv_automation.auswertung import jobs\n",
        "import PySide6\n",
        "import matplotlib\n",
    ],
)
def test_ausw_hintergrund_darf_nur_die_standardbibliothek(tmp_path: Path, inhalt: str) -> None:
    wurzel = _baum(
        tmp_path,
        {
            "__init__.py": "",
            "auswertung/__init__.py": "",
            "auswertung/jobs.py": "",
            "hintergrund.py": inhalt,
        },
    )
    assert externe_verstoesse_hintergrund(wurzel) or finde_verstoesse(wurzel)


def test_ausw_hintergrund_standardbibliothek_ist_erlaubt(tmp_path: Path) -> None:
    wurzel = _baum(
        tmp_path,
        {
            "__init__.py": "",
            "hintergrund.py": "import multiprocessing\nfrom collections.abc import Callable\n",
        },
    )
    assert externe_verstoesse_hintergrund(wurzel) == []
    assert finde_verstoesse(wurzel) == []


def test_ausw_olefile_nur_in_auswertung_nicht_in_darstellung_erlaubt(tmp_path: Path) -> None:
    wurzel = _baum(
        tmp_path,
        {"__init__.py": "", "auswertung/__init__.py": "", "auswertung/x.py": "import olefile\n"},
    )
    assert externe_verstoesse_auswertung(wurzel) == []


# Laufzeitprüfung (Subprozess, frischer Interpreter): ein AST-Test sieht keine indirekten
# Importe über Drittpakete. ``sys.modules`` des Subprozesses zeigt, was wirklich geladen wird.
_LAUFZEIT_SKRIPT = """
import importlib, sys
importlib.import_module({modul!r})
verboten = {verboten!r}
geladen = sorted(m for m in verboten if m in sys.modules)
print("GELADEN:" + ",".join(geladen))
"""


def _geladene_verbotene(modul: str, verboten: tuple[str, ...]) -> list[str]:
    skript = _LAUFZEIT_SKRIPT.format(modul=modul, verboten=verboten)
    lauf = subprocess.run(
        [sys.executable, "-I", "-c", skript],
        check=True,
        capture_output=True,
        text=True,
        env={"PYTHONPATH": str(SRC.parent)},
    )
    zeile = next(z for z in lauf.stdout.splitlines() if z.startswith("GELADEN:"))
    rest = zeile.removeprefix("GELADEN:")
    return rest.split(",") if rest else []


def test_ausw_laufzeit_darstellung_laedt_weder_qt_noch_pyplot() -> None:
    if not (SRC / "darstellung" / "__init__.py").is_file():
        pytest.skip("darstellung/ noch nicht angelegt (kommt mit T2); Regel ist vorbereitet")
    geladen = _geladene_verbotene(
        f"{PAKET}.darstellung", ("PySide6", "shiboken6", "matplotlib.pyplot", "pylab")
    )
    assert geladen == []


@pytest.mark.parametrize("untermodul", ["animation_daten", "animation3d"])
def test_ui_33_laufzeit_animation_laedt_weder_qt_noch_pyplot(untermodul: str) -> None:
    """UI-33: die 3D-Zeichenfunktion und ihre Daten kommen ohne Qt und ohne pyplot aus.

    ``mpl_toolkits.mplot3d`` ist erlaubt (ADR-029); die Laufzeitprüfung belegt, dass sein Import
    weder ``pyplot`` noch ein Qt-Paket nachlädt.
    """
    geladen = _geladene_verbotene(
        f"{PAKET}.darstellung.{untermodul}",
        ("PySide6", "shiboken6", "matplotlib.pyplot", "pylab"),
    )
    assert geladen == []


def test_ui_19_laufzeit_ks_zustand_laedt_kein_qt_und_kein_pyplot() -> None:
    """UI-19 (R-070): der Qt-freie KS-Zustand der GUI lädt weder Qt noch matplotlib."""
    geladen = _geladene_verbotene(
        f"{GUI}.ks_zustand", ("PySide6", "shiboken6", "matplotlib", "matplotlib.pyplot", "pylab")
    )
    assert geladen == []


def externe_verstoesse_sperre(wurzel: Path) -> list[str]:
    """``sperre``: nur Standardbibliothek (kein Qt, kein NumPy, kein Paketmodul)."""
    return externe_verstoesse(wurzel, "sperre", ())


def test_sk2_sperre_nutzt_nur_die_standardbibliothek() -> None:
    assert (SRC / "sperre.py").is_file()
    assert externe_verstoesse_sperre(SRC) == []
    geladen = _geladene_verbotene(
        f"{PAKET}.sperre", ("PySide6", "shiboken6", "matplotlib", "numpy", "olefile")
    )
    assert geladen == []


@pytest.mark.parametrize(
    "inhalt",
    ["import numpy\n", "from ldv_automation.sitzung import Sitzung\n", "import PySide6\n"],
)
def test_sk2_sperre_importverstoesse_werden_erkannt(tmp_path: Path, inhalt: str) -> None:
    wurzel = _baum(tmp_path, {"__init__.py": "", "sitzung.py": "", "sperre.py": inhalt})
    assert externe_verstoesse_sperre(wurzel) or finde_verstoesse(wurzel)


_SK2_BAUM = {
    "__init__.py": "",
    "sitzung.py": "",
    "sperre.py": "",
    "konfig.py": "",
    "zusammenbau.py": "",
    "skript.py": "",
    "domaene/__init__.py": "",
    "ablauf/__init__.py": "",
    "ablauf/uhr.py": "",
    "protokoll/__init__.py": "",
    "protokoll/ablage.py": "",
    "gui/__init__.py": "",
    "gui/g.py": "",
    "geraet/__init__.py": "",
    "geraet/simulator.py": "",
    "geraet/schnittstelle.py": "",
    "geraet/com/__init__.py": "",
    "geraet/com/adapter.py": "",
    "persistenz/__init__.py": "",
}


@pytest.mark.parametrize(
    ("datei", "inhalt", "teil"),
    [
        ("skript.py", "from ldv_automation.gui import g\n", "gui"),
        ("skript.py", "from ldv_automation.geraet import simulator\n", "simulator"),
        ("skript.py", "from ldv_automation.geraet.com import adapter\n", "adapter"),
        ("skript.py", "from ldv_automation.persistenz import x\n", "persistenz"),
        ("gui/g.py", "from ldv_automation import skript\n", "skript"),
        ("gui/g.py", "from ldv_automation import zusammenbau\n", "zusammenbau"),
        ("gui/g.py", "from ldv_automation import sperre\n", "sperre"),
        ("sitzung.py", "from ldv_automation import skript\n", "skript"),
        ("sitzung.py", "from ldv_automation import zusammenbau\n", "zusammenbau"),
        ("ablauf/uhr.py", "from ldv_automation import sperre\n", "sperre"),
        ("zusammenbau.py", "from ldv_automation.gui import g\n", "gui"),
        ("zusammenbau.py", "from ldv_automation import skript\n", "skript"),
    ],
)
def test_sk2_skript_zusammenbau_und_sperre_importrichtung(
    tmp_path: Path, datei: str, inhalt: str, teil: str
) -> None:
    verstoesse = finde_verstoesse(_baum(tmp_path, {**_SK2_BAUM, datei: inhalt}))
    assert any(teil in v and v.startswith(datei) for v in verstoesse), verstoesse


@pytest.mark.parametrize(
    ("datei", "inhalt"),
    [
        ("skript.py", "from ldv_automation.sitzung import Sitzung\nfrom . import sperre\n"),
        ("skript.py", "from ldv_automation.zusammenbau import erzeuge_fabrik\n"),
        ("skript.py", "from ldv_automation.ablauf.uhr import Testuhr\n"),
        ("skript.py", "from ldv_automation.protokoll.ablage import sha256_datei\n"),
        ("sitzung.py", "from ldv_automation.sperre import Betriebssperre\n"),
        ("zusammenbau.py", "from ldv_automation.geraet.simulator import Simulator\n"),
        ("zusammenbau.py", "from ldv_automation.geraet.com import adapter\n"),
    ],
)
def test_sk2_erlaubte_importe(tmp_path: Path, datei: str, inhalt: str) -> None:
    assert finde_verstoesse(_baum(tmp_path, {**_SK2_BAUM, datei: inhalt})) == []


def test_ausw_laufzeit_hintergrund_laedt_keine_drittpakete() -> None:
    if not (SRC / "hintergrund.py").is_file():
        pytest.skip("hintergrund.py noch nicht angelegt (kommt mit T1.4)")
    geladen = _geladene_verbotene(
        f"{PAKET}.hintergrund", ("PySide6", "shiboken6", "matplotlib", "numpy", "olefile")
    )
    assert geladen == []


def test_ausw_laufzeit_jobs_laden_kein_qt_und_kein_matplotlib() -> None:
    """Der Worker (spawn) importiert ``auswertung.jobs``: weder Qt noch matplotlib (Startzeit)."""
    if not (SRC / "auswertung" / "jobs.py").is_file():
        pytest.skip("auswertung/jobs.py noch nicht angelegt (kommt mit T1.4)")
    geladen = _geladene_verbotene(
        f"{PAKET}.auswertung.jobs", ("PySide6", "shiboken6", "matplotlib")
    )
    assert geladen == []


# --- Jupyter-Bericht (R-074) ----------------------------------------------------------------

#: Verboten in ``bericht`` trotz erlaubtem ``matplotlib``: wie ``darstellung``.
BERICHT_EXTERN = ("numpy", "matplotlib")

_BAUM_BERICHT = {
    "__init__.py": "",
    "auswertung/__init__.py": "",
    "bericht/__init__.py": "",
    "darstellung/__init__.py": "",
    "gui/__init__.py": "",
    "hintergrund.py": "",
    "protokoll/__init__.py": "",
    "protokoll/ablage.py": "",
    "protokoll/version.py": "",
    "sitzung.py": "",
    "skript.py": "",
}


def test_r074_bericht_importiert_nur_numpy_und_matplotlib() -> None:
    assert (SRC / "bericht").is_dir()
    assert externe_verstoesse(SRC, "bericht", BERICHT_EXTERN, DARSTELLUNG_VERBOTEN) == []


@pytest.mark.parametrize(
    "inhalt",
    [
        "from IPython.display import display\n",
        "import nbformat\n",
        "import matplotlib.pyplot as plt\n",
        "from PySide6 import QtCore\n",
    ],
)
def test_r074_verbotene_externe_importe(tmp_path: Path, inhalt: str) -> None:
    wurzel = _baum(tmp_path, {**_BAUM_BERICHT, "bericht/x.py": inhalt})
    assert externe_verstoesse(wurzel, "bericht", BERICHT_EXTERN, DARSTELLUNG_VERBOTEN)


@pytest.mark.parametrize(
    ("datei", "inhalt", "erlaubt"),
    [
        ("bericht/x.py", "from ldv_automation.auswertung import laden\n", True),
        ("bericht/x.py", "from ldv_automation.darstellung import stil\n", True),
        ("bericht/x.py", "from ldv_automation.protokoll.version import BuildInfo\n", True),
        ("gui/x.py", "from ldv_automation.bericht import jobs\n", True),
        ("__main__.py", "from ldv_automation.bericht import kommandozeile\n", True),
        ("bericht/x.py", "from ldv_automation.protokoll import ablage\n", False),
        ("bericht/x.py", "from ldv_automation.gui import tokens\n", False),
        ("bericht/x.py", "from ldv_automation.sitzung import Sitzung\n", False),
        ("bericht/x.py", "from ldv_automation.skript import oeffne\n", False),
        ("auswertung/x.py", "from ldv_automation.bericht import jobs\n", False),
        ("darstellung/x.py", "from ldv_automation.bericht import jobs\n", False),
        ("skript.py", "from ldv_automation.bericht import jobs\n", False),
    ],
)
def test_r074_interne_importe(tmp_path: Path, datei: str, inhalt: str, erlaubt: bool) -> None:
    verstoesse = finde_verstoesse(_baum(tmp_path, {**_BAUM_BERICHT, datei: inhalt}))
    assert (verstoesse == []) is erlaubt


# --- Benachrichtigung (R-025, Paket A6) -----------------------------------------------------


def externe_verstoesse_benachrichtigung(wurzel: Path) -> list[str]:
    """``benachrichtigung``: nur Standardbibliothek; pywin32 nur in ``outlook.py``."""
    return [
        v
        for v in externe_verstoesse(wurzel, "benachrichtigung", ())
        if not (
            v.startswith("benachrichtigung/outlook.py") and ("win32com" in v or "pythoncom" in v)
        )
    ]


def test_a6_benachrichtigung_im_echten_quellbaum_regelkonform() -> None:
    assert (SRC / "benachrichtigung").is_dir()
    assert externe_verstoesse_benachrichtigung(SRC) == []
    assert finde_verstoesse(SRC) == []


@pytest.mark.parametrize(
    ("datei", "inhalt"),
    [
        ("benachrichtigung/x.py", "from ldv_automation.ablauf import steuerung\n"),
        ("benachrichtigung/x.py", "from ldv_automation.gui import tokens\n"),
        ("benachrichtigung/x.py", "from ldv_automation.sitzung import Sitzung\n"),
        ("benachrichtigung/x.py", "from ..domaene import eintraege\n"),
        ("benachrichtigung/x.py", "import win32com.client\n"),
        ("benachrichtigung/kanal.py", "import pythoncom\n"),
    ],
)
def test_a6_benachrichtigung_verstoesse_werden_erkannt(
    tmp_path: Path, datei: str, inhalt: str
) -> None:
    dateien = {
        "__init__.py": "",
        "ablauf/__init__.py": "",
        "ablauf/steuerung.py": "",
        "domaene/__init__.py": "",
        "domaene/eintraege.py": "",
        "gui/__init__.py": "",
        "gui/tokens.py": "",
        "sitzung.py": "class Sitzung: ...\n",
        "benachrichtigung/__init__.py": "",
        "benachrichtigung/kanal.py": "",
    }
    dateien[datei] = inhalt
    wurzel = _baum(tmp_path, dateien)
    assert externe_verstoesse_benachrichtigung(wurzel) or finde_verstoesse(wurzel)


@pytest.mark.parametrize(
    "inhalt",
    ["import win32com.client\nimport pythoncom\n", "import pythoncom\n"],
)
def test_a6_pywin32_ist_in_outlook_py_erlaubt(tmp_path: Path, inhalt: str) -> None:
    wurzel = _baum(
        tmp_path,
        {
            "__init__.py": "",
            "benachrichtigung/__init__.py": "",
            "benachrichtigung/outlook.py": "from __future__ import annotations\n" + inhalt,
        },
    )
    assert externe_verstoesse_benachrichtigung(wurzel) == []
    assert finde_verstoesse(wurzel) == []


def test_a6_pywin32_in_anderer_datei_der_benachrichtigung_ist_verboten(tmp_path: Path) -> None:
    wurzel = _baum(
        tmp_path,
        {
            "__init__.py": "",
            "benachrichtigung/__init__.py": "",
            "benachrichtigung/kanal.py": "import win32com.client\n",
        },
    )
    assert any(v.startswith("benachrichtigung/kanal.py") for v in finde_verstoesse(wurzel))
    assert externe_verstoesse_benachrichtigung(wurzel)


def test_a6_ablauf_und_sitzung_duerfen_benachrichtigung_importieren(tmp_path: Path) -> None:
    wurzel = _baum(
        tmp_path,
        {
            "__init__.py": "",
            "benachrichtigung/__init__.py": "",
            "benachrichtigung/modell.py": "",
            "ablauf/__init__.py": "",
            "ablauf/steuerung.py": "from ldv_automation.benachrichtigung.modell import Anlass\n",
            "sitzung.py": "from ldv_automation.benachrichtigung import Anlass\n",
        },
    )
    assert finde_verstoesse(wurzel) == []
