"""``lese_fft_kopf`` (R-024, Paket A8-1): nur der Stream ``Info/DAQ_Settings_Fft/Fft``.

Referenz: ``Input/20261012_ref_Mitte.svd`` (1600 Linien, Bandbreite 1000 Hz, Δf = 0,625 Hz,
fs = 2500 Hz, N = 4000; ohne Datei übersprungen). Defekte Dateien werden synthetisch erzeugt.
"""

from __future__ import annotations

import io
import struct
from pathlib import Path
from types import TracebackType

import olefile
import pytest

from ldv_automation.auswertung import svd_lesen
from ldv_automation.auswertung.svd_lesen import SvdFormatFehler, lese_fft_kopf

BEISPIEL = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
OLE_KENNUNG = bytes.fromhex("d0cf11e0a1b11ae1")


@pytest.mark.skipif(not BEISPIEL.is_file(), reason="Messdatei nicht vorhanden")
def test_beispieldatei() -> None:
    kopf = lese_fft_kopf(BEISPIEL)
    assert kopf.linien == 1600
    assert kopf.delta_f_hz == 0.625
    assert kopf.bandbreite_hz == 1000.0
    assert kopf.abtastfrequenz_hz == 2500.0 and kopf.abtastwerte == 4000


@pytest.mark.skipif(not BEISPIEL.is_file(), reason="Messdatei nicht vorhanden")
def test_stimmt_mit_dem_vollstaendigen_leser_ueberein() -> None:
    kopf = lese_fft_kopf(BEISPIEL)
    voll = svd_lesen.lese_svd(BEISPIEL)
    assert voll.fft == kopf


def test_fehlende_datei(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        lese_fft_kopf(tmp_path / "gibt_es_nicht.svd")


def test_keine_ole_datei(tmp_path: Path) -> None:
    pfad = tmp_path / "kein_ole.svd"
    pfad.write_text('{"kennung": "simulator"}', encoding="utf-8")
    with pytest.raises(SvdFormatFehler, match="Kein OLE"):
        lese_fft_kopf(pfad)


def test_leere_datei(tmp_path: Path) -> None:
    pfad = tmp_path / "leer.svd"
    pfad.write_bytes(b"")
    with pytest.raises(SvdFormatFehler):
        lese_fft_kopf(pfad)


def test_beschaedigter_ole_kopf(tmp_path: Path) -> None:
    pfad = tmp_path / "defekt.svd"
    pfad.write_bytes(OLE_KENNUNG + bytes(600))
    with pytest.raises(SvdFormatFehler):
        lese_fft_kopf(pfad)


def test_abgeschnittene_beispieldatei(tmp_path: Path) -> None:
    if not BEISPIEL.is_file():
        pytest.skip("Messdatei nicht vorhanden")
    pfad = tmp_path / "abgeschnitten.svd"
    pfad.write_bytes(BEISPIEL.read_bytes()[:5000])
    with pytest.raises((OSError, SvdFormatFehler)):
        lese_fft_kopf(pfad)


class _FakeOle:
    def __init__(self, stroeme: dict[str, bytes]) -> None:
        self._stroeme = stroeme
        self.geoeffnet: list[str] = []

    def __enter__(self) -> _FakeOle:
        return self

    def __exit__(
        self,
        art: type[BaseException] | None,
        wert: BaseException | None,
        spur: TracebackType | None,
    ) -> None:
        return None

    def exists(self, pfad: str) -> bool:
        return pfad in self._stroeme

    def openstream(self, pfad: str) -> io.BytesIO:
        self.geoeffnet.append(pfad)
        return io.BytesIO(self._stroeme[pfad])


def _mit_stroemen(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, stroeme: dict[str, bytes]
) -> _FakeOle:
    pfad = tmp_path / "x.svd"
    pfad.write_bytes(b"x")
    ole = _FakeOle(stroeme)
    monkeypatch.setattr(olefile, "isOleFile", lambda _p: True)
    monkeypatch.setattr(olefile, "OleFileIO", lambda _p: ole)
    return ole


def _fft(fs: float, linien: int, n: int, start: float = 0.0, bw: float | None = None) -> bytes:
    bandbreite = linien * fs / n if bw is None else bw
    return struct.pack("<idiidddd", 2, fs, linien, n, start, bandbreite, start + bandbreite, 0.0)


def test_liest_nur_den_fft_strom(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ole = _mit_stroemen(
        monkeypatch, tmp_path, {"Info/DAQ_Settings_Fft/Fft": _fft(2500.0, 1600, 4000)}
    )
    kopf = lese_fft_kopf(tmp_path / "x.svd")
    assert (kopf.linien, kopf.delta_f_hz, kopf.bandbreite_hz) == (1600, 0.625, 1000.0)
    assert ole.geoeffnet == ["Info/DAQ_Settings_Fft/Fft"]


def test_fehlender_strom(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _mit_stroemen(monkeypatch, tmp_path, {})
    with pytest.raises(SvdFormatFehler, match="Stream fehlt"):
        lese_fft_kopf(tmp_path / "x.svd")


@pytest.mark.parametrize(
    "daten",
    [b"", _fft(2500.0, 1600, 4000)[:20], _fft(2500.0, 1600, 4000, start=100.0)],
    ids=["leer", "zu_kurz", "zoom_start_ungleich_0"],
)
def test_defekter_strom(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, daten: bytes) -> None:
    _mit_stroemen(monkeypatch, tmp_path, {"Info/DAQ_Settings_Fft/Fft": daten})
    with pytest.raises(SvdFormatFehler):
        lese_fft_kopf(tmp_path / "x.svd")


def test_unplausible_bandbreite(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _mit_stroemen(
        monkeypatch,
        tmp_path,
        {"Info/DAQ_Settings_Fft/Fft": _fft(2500.0, 1600, 4000, bw=999.0)},
    )
    with pytest.raises(SvdFormatFehler):
        lese_fft_kopf(tmp_path / "x.svd")
