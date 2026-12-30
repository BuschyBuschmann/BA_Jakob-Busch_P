"""Strg+C im Nachlauf: Die ursprüngliche Fehlerursache der Messung bleibt im Protokoll (A5-3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from test_skript_messanregung import (
    ANREGUNG,
    FREI,
    _ereignisse,
    _huelle,
    _messung,
    _protokolle,
    _sim,
)

from ldv_automation.geraet.schnittstelle import GeraeteFehler
from ldv_automation.geraet.simulator import GeneratorBleibtAn

URSACHE = {"art": "geraet", "text": "Scanstart fehlgeschlagen"}


@pytest.mark.parametrize("bleibt_an", [True, False], ids=["generator_an", "generator_aus"])
@pytest.mark.parametrize("mit_fehler", [True, False], ids=["nach_scanfehler", "ohne_fehler"])
def test_ursache_bleibt_bei_strg_c_im_nachlauf(
    tmp_path: Path, bleibt_an: bool, mit_fehler: bool
) -> None:
    drehbuch = (GeneratorBleibtAn(vorgang=0),) if bleibt_an else ()
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=drehbuch)
    with huelle as s:
        _messung(s, tmp_path, ANREGUNG)
        sim = _sim(fabrik)
        echt_scan, echt_lesen = sim.starte_scan, sim.lies_generator
        gestartet, unterbrochen = [False], [False]

        def scan(zieldatei: str) -> None:
            echt_scan(zieldatei)
            gestartet[0] = True
            if mit_fehler:
                raise GeraeteFehler(URSACHE["text"], methode="starte_scan")

        def lesen() -> Any:
            if gestartet[0] and not unterbrochen[0]:
                unterbrochen[0] = True
                raise KeyboardInterrupt
            return echt_lesen()

        sim.starte_scan = scan  # type: ignore[method-assign]
        sim.lies_generator = lesen  # type: ignore[method-assign]
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
    protokoll = _protokolle(tmp_path)[0]
    if not mit_fehler:
        assert "ursache_vor_unterbrechung" not in protokoll
        return
    feld = protokoll["ursache_vor_unterbrechung"]
    assert feld["art"] == URSACHE["art"] and URSACHE["text"] in feld["text"]
    assert URSACHE["text"] in _ereignisse(tmp_path)
    if bleibt_an:  # GERAET_UNKLAR: die Ursache steht auch im Fehlertext
        assert protokoll["status"] == "fehler"
        assert URSACHE["text"] in protokoll["fehler"]["text"]
    else:
        assert protokoll["status"] == "abgebrochen"
