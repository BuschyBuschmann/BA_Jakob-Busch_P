"""R-080: Ein Durchgang aus dem Skript entspricht einem gleichen Durchgang direkt über die Sitzung;
verglichen werden die normalisierten Protokolle.

Die direkte Seite bildet die Oberfläche nach: ``Sitzung.starte`` ohne ``quelle`` (Standard
``oberflaeche``), Einrichtung wie ``__main__.erzeuge_sitzung``. ``quelle`` und ``skript`` werden nur
auf Protokoll- und ``durchgang_start``-Ebene herausgenommen (nicht rekursiv) und getrennt auf die
erwarteten, unterschiedlichen Werte geprüft."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from skript_hilfen import Fabrik, messdaten, oeffne_sync, set_datei, sperrdatei

from ldv_automation.ablauf.steuerung import DurchgangErgebnis
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.eintraege import Messung, Pausenpunkt
from ldv_automation.konfig import STANDARD
from ldv_automation.protokoll.ablage import ENDUNG_MESSDATEI, EREIGNISPROTOKOLL, WARTESCHLANGENKOPIE
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import PausenPolitik, Politik
from ldv_automation.zusammenbau import erzeuge_achsenleser

UUID_MUSTER = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
ZEIT_MUSTER = re.compile(
    r"\d{4}-\d{2}-\d{2}[T_]\d{2}[:]?\d{2}[:]?\d{2}(?:\.\d+)?(?:[+-]\d{2}:\d{2}|Z)?"
)
#: Schlüssel, die sich zwischen den Läufen unterscheiden sollen (nur oberste Ebene eines
#: Messprotokolls und Ereignis ``durchgang_start``; nicht rekursiv).
VERSCHIEDEN = ("quelle", "skript")


def _normal(wert: object, wurzel: Path, tmp_path: Path) -> object:
    """Ersetzt UUIDs, Zeitangaben und Pfade durch Platzhalter (rekursiv; löscht keine Schlüssel)."""
    if isinstance(wert, dict):
        return {k: _normal(v, wurzel, tmp_path) for k, v in wert.items()}
    if isinstance(wert, list):
        return [_normal(v, wurzel, tmp_path) for v in wert]
    if isinstance(wert, str):
        text = wert.replace(str(wurzel), "<wurzel>").replace(str(tmp_path), "<tmp>")
        text = UUID_MUSTER.sub("<uuid>", text)
        return ZEIT_MUSTER.sub("<zeit>", text)
    return wert


def _lies(
    ordner: Path, wurzel: Path, tmp_path: Path
) -> tuple[dict[str, object], dict[str, list[object]]]:
    """Normalisierter Inhalt eines Durchgangsordners und getrennt die Herkunftsangaben."""
    ereignisse = [
        json.loads(z) for z in (ordner / EREIGNISPROTOKOLL).read_text("utf-8").splitlines()
    ]
    protokolle = [json.loads(p.read_text("utf-8")) for p in sorted(ordner.glob("*.protokoll.json"))]
    kopie = json.loads((ordner / WARTESCHLANGENKOPIE).read_text("utf-8"))
    herkunft: dict[str, list[object]] = {"protokolle": [], "start": []}
    for e in ereignisse:
        e.pop("zeit", None)
        if e["art"] == "durchgang_start":
            herkunft["start"].append({k: e.pop(k) for k in VERSCHIEDEN})
    for p in protokolle:
        herkunft["protokolle"].append({k: p.pop(k) for k in VERSCHIEDEN})
    inhalt = {
        "ereignisse": ereignisse,
        "protokolle": protokolle,
        "warteschlange": kopie,
        "dateien": sorted(p.name for p in ordner.iterdir()),
    }
    return _normal(inhalt, wurzel, tmp_path), herkunft  # type: ignore[return-value]


def _direkt(tmp_path: Path, betriebsart: Betriebsart) -> tuple[Path, Path]:
    """Direkter Lauf über die Sitzung, so wie die Oberfläche ihn auslöst."""
    uhr = Testuhr()
    wurzel = messdaten(tmp_path, "daten_direkt")
    s = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        betriebsart=betriebsart,
        uhr=uhr,
        messdaten_wurzel=wurzel,
        konfiguration=STANDARD.ablauf_konfiguration(),  # wie ``__main__.erzeuge_sitzung``
        aufruf_warnung_s=STANDARD.aufruf_warnung_s,
        konfiguration_info=STANDARD.protokoll_info(),
        achsenleser=erzeuge_achsenleser(),  # wie ``__main__.erzeuge_sitzung`` (R-024)
    )
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    setze = str(set_datei(tmp_path))
    s.einfuegen(
        0, Messung(name="Platte_Mitte", einstellungsdatei=setze, parameter={"fft.linien": 800})
    )
    s.einfuegen(1, Pausenpunkt(text="Sensorkopf umsetzen"))
    s.einfuegen(2, Messung(name="Platte_Rand", einstellungsdatei=setze, zeitlimit_s=120.0))
    s.starte(s.zustandsbild().durchgangsname)
    s.verarbeite()
    s.bestaetige()
    s.verarbeite()
    bild = s.zustandsbild()
    assert bild.ergebnis is DurchgangErgebnis.VOLLSTAENDIG and bild.durchgangsordner
    return Path(bild.durchgangsordner), wurzel


def _skript(tmp_path: Path, betriebsart: Betriebsart, *, messen: bool) -> tuple[Path, Path]:
    wurzel = messdaten(tmp_path, "daten_skript")
    with oeffne_sync(tmp_path, messdaten=wurzel, betriebsart=betriebsart) as s:
        setze = set_datei(tmp_path)
        s.messung("Platte_Mitte", setze)
        s.pausenpunkt("Sensorkopf umsetzen")
        s.messung("Platte_Rand", setze, zeitlimit_s=120.0)
        s.setze_parameter("Platte_Mitte", fft__linien=800)  # gleicher Endzustand wie direkt
        politik = Politik(pausenpunkt=PausenPolitik.BESTAETIGEN)
        bericht = s.messen(politik=politik) if messen else s.trockenlauf(politik=politik)
    assert bericht.vollstaendig and bericht.ordner is not None
    return bericht.ordner, wurzel


@pytest.mark.parametrize(
    ("betriebsart", "messen"),
    [(Betriebsart.TROCKENLAUF, False), (Betriebsart.SIMULATOR, True)],
    ids=["trockenlauf", "simulator-messen"],
)
def test_skript_und_direkter_durchgang_stimmen_ueberein(
    tmp_path: Path, betriebsart: Betriebsart, messen: bool
) -> None:
    direkt, w_direkt = _direkt(tmp_path, betriebsart)
    skript, w_skript = _skript(tmp_path, betriebsart, messen=messen)
    a, herkunft_a = _lies(direkt, w_direkt, tmp_path)
    b, herkunft_b = _lies(skript, w_skript, tmp_path)
    assert herkunft_a["start"] == [{"quelle": "oberflaeche", "skript": None}]
    assert [h["quelle"] for h in herkunft_b["start"]] == ["skript"]  # type: ignore[index]
    assert all(h == {"quelle": "oberflaeche", "skript": None} for h in herkunft_a["protokolle"])
    assert len(herkunft_b["protokolle"]) == 2 and all(
        h["quelle"] == "skript" and h["skript"]["pfad"]  # type: ignore[index]
        for h in herkunft_b["protokolle"]
    )
    assert a["dateien"] == b["dateien"]
    assert a["warteschlange"] == b["warteschlange"]
    arten_a = [e["art"] for e in a["ereignisse"]]  # type: ignore[attr-defined]
    arten_b = [e["art"] for e in b["ereignisse"]]  # type: ignore[attr-defined]
    assert arten_a == arten_b
    assert a["ereignisse"] == b["ereignisse"]
    assert len(a["protokolle"]) == len(b["protokolle"]) == 2  # type: ignore[arg-type]
    assert a["protokolle"] == b["protokolle"]


def test_messdateien_beider_laeufe_sind_gleich(tmp_path: Path) -> None:
    direkt, _ = _direkt(tmp_path, Betriebsart.SIMULATOR)
    skript, _ = _skript(tmp_path, Betriebsart.SIMULATOR, messen=True)
    a = sorted(direkt.glob("*" + ENDUNG_MESSDATEI))
    b = sorted(skript.glob("*" + ENDUNG_MESSDATEI))
    assert [p.name for p in a] == [p.name for p in b] and len(a) == 2
    assert [p.read_bytes() for p in a] == [p.read_bytes() for p in b]


def test_unterschied_ist_nur_quelle_und_skript(tmp_path: Path) -> None:
    direkt, _ = _direkt(tmp_path, Betriebsart.TROCKENLAUF)
    skript, _ = _skript(tmp_path, Betriebsart.TROCKENLAUF, messen=False)
    p_direkt = json.loads(next(direkt.glob("*.protokoll.json")).read_text("utf-8"))
    p_skript = json.loads(next(skript.glob("*.protokoll.json")).read_text("utf-8"))
    unterschiede = {k for k in p_direkt if k in p_skript and p_direkt[k] != p_skript[k]}
    assert {"quelle", "skript"} <= unterschiede
    assert p_direkt["quelle"] == "oberflaeche" and p_skript["quelle"] == "skript"
    assert p_direkt["skript"] is None and p_skript["skript"]["pfad"]


def test_simulator_laeufe_legen_keine_sperrdatei_an(tmp_path: Path) -> None:
    """Die Betriebssperre gilt nur für die echte PSV; im Messdaten-Ordner liegt nie eine."""
    _, wurzel = _skript(tmp_path, Betriebsart.TROCKENLAUF, messen=False)
    assert not list(wurzel.rglob("*.sperre"))
    assert not sperrdatei(tmp_path).exists()
