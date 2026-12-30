"""Ausgabeobjekte: Maskierung von Fremdtext, Tabellen, Bilder."""

from __future__ import annotations

import matplotlib
import pytest
from matplotlib.figure import Figure

from ldv_automation.bericht.anzeige import Bild, Text, dezimalkomma, maskiere, tabelle, zeichne_bild
from ldv_automation.darstellung.stil import Plotstil
from ldv_automation.darstellung.zeichnung import Zeichnung


@pytest.mark.parametrize(
    ("roh", "soll"),
    [
        ("Vib Z", "Vib Z"),
        ("|H1|", r"\|H1\|"),
        ("<script>&", "&lt;script&gt;&amp;"),
        ("a\nb\r\nc", "a b c"),
        ("a`b*c_d$e", r"a\`b\*c\_d\$e"),
        ("[x](http://y)", r"\[x\](http://y)"),
        ("D:\\Daten\\1", r"D:\\Daten\\1"),
        ("a\u202egnp.svd", r"a\\u202egnp.svd"),
        ("\u2066x\u2069\u200f", r"\\u2066x\\u2069\\u200f"),
    ],
)
def test_maskiere(roh: str, soll: str) -> None:
    assert maskiere(roh) == soll


@pytest.mark.parametrize("nr", [*range(0x202A, 0x202F), *range(0x2066, 0x206A), 0x200E, 0x200F])
def test_richtungszeichen_werden_sichtbar_statt_wirksam(nr: int) -> None:
    """FINAL-SW-2-REV N3: Bidi-Zeichen in Dateinamen drehen den Berichtstext nicht um."""
    assert maskiere(f"a{chr(nr)}b") == rf"a\\u{nr:04x}b"


def test_dezimalkomma_wandelt_zahlen_aber_keine_namen() -> None:
    assert dezimalkomma("größtes Verhältnis 1.00002 (Grenze 1 + 1e-05)") == (
        "größtes Verhältnis 1,00002 (Grenze 1 + 1e-05)"
    )
    assert dezimalkomma("Werte in (1, 1.0001] auf 1") == "Werte in (1; 1,0001] auf 1"
    assert dezimalkomma("0.5·Δf (1.5·Δf a); B ±0.02, 1.5e-05.") == (
        "0,5·Δf (1,5·Δf a); B ±0,02, 1,5e-05."
    )
    for name in ("v1.2.3", "2026.12.30", "scan1.5a.svd", "messung_1.0", "Kap. 4", "1.svd"):
        assert dezimalkomma(name) == name


def test_tabelle_hat_kopf_trennzeile_und_maskierte_zellen() -> None:
    zeilen = tabelle(("Größe", "Wert"), [("|H1|", "1,5"), ("x\ny", "–")]).split("\n")
    assert zeilen == ["| Größe | Wert |", "| --- | --- |", r"| \|H1\| | 1,5 |", "| x y | – |"]


def test_tabelle_weist_falsche_spaltenzahl_ab() -> None:
    with pytest.raises(ValueError, match="Spalten"):
        tabelle(("a", "b"), [("1",)])


def test_text_zeigt_markdown_und_denselben_text_als_ersatz() -> None:
    t = Text("**x**")
    assert t._repr_markdown_() == repr(t) == "**x**"


def test_zeichne_bild_liefert_png_unabhaengig_von_matplotlibrc() -> None:
    def zeichne(fig: Figure, daten: int, _opt: None, _stil: Plotstil) -> Zeichnung:
        ax = fig.add_subplot()
        ax.plot([0, daten])
        return Zeichnung(figure=fig, achsen=(ax,))

    bild = zeichne_bild(zeichne, 1, None, "Linie")
    with matplotlib.rc_context(
        {"savefig.dpi": 30, "figure.dpi": 30, "font.family": "monospace", "savefig.bbox": "tight"}
    ):
        anders = zeichne_bild(zeichne, 1, None, "Linie")
    assert isinstance(bild, Bild)
    assert bild._repr_png_().startswith(b"\x89PNG\r\n")
    assert bild.png == anders.png
    assert repr(bild) == "Bild: Linie"
