"""Qt-freier Zustand des lokalen KS (``gui.ks_zustand``, R-070, UI-19); ohne Qt lauffähig."""

from __future__ import annotations

import subprocess
import sys

import numpy as np
import pytest

from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.gui import ks_zustand as kz
from ldv_automation.gui.ks_zustand import KsZustand

PLATTE = np.array(
    [[0.0, 0.0, 0.0], [0.3, 0.0, 0.0], [0.0, 0.1, 0.05], [0.3, 0.1, 0.05]], dtype=np.float64
)
ELEMENTE = ((0, 1, 2), (1, 3, 2))
LABELS = (10, 11, 12, 13)


def _an(
    z: KsZustand, a2: AnnahmenStufe2, punkt: int | None = 1, elemente: object = ELEMENTE
) -> None:
    z.an = True
    z.aktualisiere(
        quelle=PLATTE,
        koordinaten_m=PLATTE,
        elemente=elemente,  # type: ignore[arg-type]
        punkt=punkt,
        labels=LABELS,
        annahmen2=a2,
        grund=None,
    )


def test_sichtbarkeit_und_wirkung_je_ansicht() -> None:
    assert [kz.ks_sichtbar(n) for n in range(1, 7)] == [True, True, False, True, False, False]
    assert [kz.ks_wirkt(n) for n in range(1, 7)] == [True, True, False, True, False, True]


def test_sperrgrund_reihenfolge() -> None:
    assert kz.sperr_grund(hat_elemente=False, phase_ok=False, punkt=None) == kz.TEXT_GRUND_ELEMENTE
    assert kz.sperr_grund(hat_elemente=True, phase_ok=False, punkt=None) == kz.TEXT_GRUND_PHASE
    assert kz.sperr_grund(hat_elemente=True, phase_ok=True, punkt=None) == kz.TEXT_GRUND_PUNKT
    assert kz.sperr_grund(hat_elemente=True, phase_ok=True, punkt=0) is None


def test_komponententexte() -> None:
    assert [kz.komponente_text(c, lokal=True) for c in ("X", "Y", "Z", "3D")] == [
        "x'",
        "y'",
        "z'",
        "3D",
    ]
    assert kz.komponente_text("X", lokal=False) == "X"


def test_zustand_bildet_ks_und_cached() -> None:
    a2 = AnnahmenStufe2()
    z = KsZustand()
    _an(z, a2)
    assert z.ks is not None and z.fehler is None and not z.blockiert
    erstes = z.ks
    _an(z, a2)
    assert z.ks is erstes  # Zwischenspeicher
    z.umkehren = True
    _an(z, a2)
    assert z.ks is not erstes and z.ks is not None and z.ks.umgekehrt
    assert np.allclose(z.ks.drehung[2], -erstes.drehung[2])
    _an(z, AnnahmenStufe2())  # andere Instanz: neu gerechnet
    assert z.ks is not None


def test_zustand_fehler_ohne_element_und_zuruecksetzen() -> None:
    z = KsZustand()
    _an(z, AnnahmenStufe2(), punkt=3, elemente=((0, 1, 2),))
    assert z.ks is None and z.fehler is not None and z.blockiert
    assert z.fehler_label == "13"
    liste = kz.hinweisliste(z)
    assert [h.rang for h in liste] == [1] and liste[0].stil == "fehler"
    assert liste[0].text.startswith("Kein lokales KS am Punkt 13")
    assert z.zuruecksetzen() is True
    assert not z.an and z.ks is None and z.fehler is None
    assert z.zuruecksetzen() is False


def test_zustand_gesperrt_bildet_kein_ks() -> None:
    z = KsZustand()
    z.an = True
    z.aktualisiere(
        quelle=PLATTE,
        koordinaten_m=PLATTE,
        elemente=ELEMENTE,
        punkt=None,
        labels=LABELS,
        annahmen2=AnnahmenStufe2(),
        grund=kz.TEXT_GRUND_PUNKT,
    )
    assert z.ks is None and z.fehler is None
    assert kz.hinweisliste(z) == ()
    assert kz.status_text(z, kz.TEXT_GRUND_PUNKT) == kz.TEXT_GRUND_PUNKT


def test_standardhinweis_stempel_und_status_solange_m12_offen() -> None:
    z = KsZustand()
    _an(z, AnnahmenStufe2())
    assert z.ks is not None and kz.m12_offen(z.ks)
    liste = kz.hinweisliste(z)
    assert liste[-1].rang == 5 and liste[-1].text == kz.TEXT_STANDARDHINWEIS
    assert kz.stempel_zeile(z.ks) == "Lokales KS am Punkt 11 · M12 Annahme"
    status = kz.status_text(z, None)
    assert status.startswith("KS am Punkt 11") and status.endswith(kz.TEXT_STANDARDHINWEIS)
    z.umkehren = True
    _an(z, AnnahmenStufe2())
    assert z.ks is not None
    assert kz.stempel_zeile(z.ks) == "Lokales KS am Punkt 11; Normale umgekehrt · M12 Annahme"


def test_m12_bestaetigt_entfaellt_standardhinweis() -> None:
    a2 = AnnahmenStufe2(status={"M12": "bestätigt"})
    z = KsZustand()
    _an(z, a2)
    assert z.ks is not None and not kz.m12_offen(z.ks)
    assert all(h.rang != 5 for h in kz.hinweisliste(z))
    assert "M12" not in kz.stempel_zeile(z.ks)


def test_prioritaet_unsicher_vor_ersatz_vor_daten_vor_standard() -> None:
    z = KsZustand()
    _an(z, AnnahmenStufe2(e_ref=(0.0, 0.894, 0.447)))  # Normale ⟂ e_ref: Vorzeichen unsicher
    assert z.ks is not None and z.ks.orientierung_unsicher
    liste = kz.hinweisliste(z, ["Kohärenz niedrig"])
    raenge = [h.rang for h in liste]
    assert raenge == sorted(raenge) and raenge[0] == 2 and raenge[-1] == 5
    assert (4, "Kohärenz niedrig") in [(h.rang, h.text) for h in liste]
    assert kz.hinweisliste(KsZustand()) == ()  # KS aus


def test_modul_ist_qt_frei() -> None:
    code = (
        "import sys, ldv_automation.gui.ks_zustand;"
        "assert not any(m.startswith('PySide6') for m in sys.modules)"
    )
    erg = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert erg.returncode == 0, erg.stderr


@pytest.mark.parametrize("label", ["x", "y"])
def test_tooltip_nennt_punkt(label: str) -> None:
    assert label in kz.komponenten_tooltip(label)
