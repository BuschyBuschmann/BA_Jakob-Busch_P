"""R-070, Etappe K3: lokale Amplituden in der Kennwerttabelle und ``vergleich_job`` mit ``ks``.

Synthetische Messdaten ``dar_daten.synthetische_messdaten`` (6 Punkte, Moden 10 und 20 Hz).
Relationen gegen den Kern, rtol 1e-12 (Rundung 1e-16 mal Summe dreier Produkte); MAC, Frequenz
und ζ bleiben im Ursprungs-KS (FG-06 3.4, MAC bei gemeinsamem R invariant).
"""

from __future__ import annotations

import dataclasses
import math
import pickle

import dar_daten as dd
import numpy as np
import pytest

import ldv_automation.auswertung.jobs as jobmodul
import ldv_automation.auswertung.kennwerte as kennwertmodul
from ldv_automation.auswertung import Messdaten, werte_aus
from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.auswertung.daten import Herkunft
from ldv_automation.auswertung.jobs import vergleich_job
from ldv_automation.auswertung.kennwerte import (
    HINWEIS_LOKAL_KANAL_FEHLT,
    KennwertEingang,
    erstelle_kennwerttabelle,
)
from ldv_automation.auswertung.laden import Dateieinstellungen, Geladen
from ldv_automation.auswertung.lokal_ks import LokalesKs, drehe_nach_lokal, konstruiere_ks
from ldv_automation.auswertung.mittel import punktmittel_betrag

TOL_REL = 1e-12
KANAELE = ("Vib X", "Vib Y", "Vib Z")
PAAR = ("Vib Z", "Ref1")
D90 = [[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]  # 90° um z


@pytest.fixture(scope="module")
def md() -> Messdaten:
    return dd.synthetische_messdaten()


@pytest.fixture(scope="module")
def ks() -> LokalesKs:
    t, p = math.radians(37.0), math.radians(110.0)
    n = [math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)]
    return konstruiere_ks(n, annahmen2=AnnahmenStufe2(drehung_komponenten=D90))


def test_kennwerte_amplitude_lokal(md: Messdaten, ks: LokalesKs) -> None:
    au = werte_aus(md)
    eingaenge = [KennwertEingang(name="A", auswertung=au), KennwertEingang(name="B", auswertung=au)]
    paar = ("Vib Z", "Ref1")
    ohne = erstelle_kennwerttabelle(eingaenge, paar)
    assert all(z is None or z.amplitude_lokal is None for r in ohne.zeilen for z in r.zellen)
    assert ohne.lokal is None
    tab = erstelle_kennwerttabelle(eingaenge, paar, ks=ks)
    assert tab.lokal is ks and tab.hinweise[: len(ks.hinweise)] == ks.hinweise
    assert any("Amplituden je Komponente x', y', z'" in h for h in tab.hinweise)
    pas = [au.paare[(k, "Ref1")] for k in KANAELE]
    h1 = np.stack([p.frf.h1 for p in pas], axis=1)
    lokal = drehe_nach_lokal(h1, ks, achse=1)
    sp = au.paare[paar].spitzen.spitzen
    assert len(tab.zeilen) == len(sp) == 2
    for zeile, spitze in zip(tab.zeilen, sp, strict=True):
        for zelle in zeile.zellen:
            assert zelle is not None and zelle.amplitude_lokal is not None
            soll = [
                punktmittel_betrag(
                    lokal[:, c, spitze.k : spitze.k + 1], pas[0].paar.gueltig
                ).mittel_betrag[0]  # type: ignore[index]
                for c in range(3)
            ]
            assert zelle.n_punkte_lokal == int(
                punktmittel_betrag(
                    lokal[:, 0, spitze.k : spitze.k + 1], pas[0].paar.gueltig
                ).n_mittel[0]
            )
            assert zelle.n_punkte_lokal is not None and zelle.n_punkte_lokal <= zelle.n_punkte
            assert np.allclose(zelle.amplitude_lokal, soll, rtol=TOL_REL, atol=0.0)
            # Frequenz, ζ und Amplitude der Spitze (Betragsmittel |H1| Vib Z) bleiben
            assert zelle.f_hz == ohne.zeilen[zeile.nummer - 1].zellen[0].f_hz  # type: ignore[union-attr]
            assert zelle.amplitude == spitze.hoehe


def test_kennwerte_ks_mit_identitaet_stimmt_mit_betragsmittel_z(md: Messdaten) -> None:
    # R = I (Normale +z), D = I: z' ist Vib Z; z' = Betragsmittel |H1| an der Spitzenlinie
    au = werte_aus(md)
    ks_i = konstruiere_ks([0.0, 0.0, 1.0])
    tab = erstelle_kennwerttabelle(
        [KennwertEingang(name="A", auswertung=au)], ("Vib Z", "Ref1"), ks=ks_i
    )
    for zeile in tab.zeilen:
        z = zeile.zellen[0]
        assert z is not None and z.amplitude_lokal is not None
        k = au.paare[("Vib Z", "Ref1")].spitzen.spitzen[zeile.nummer - 1].k
        linienwert = au.paare[("Vib Z", "Ref1")].mittel_h1.mittel_betrag[k]  # type: ignore[index]
        assert z.amplitude_lokal[2] == linienwert  # dieselbe Mittelung derselben Linie, exakt


def test_kennwerte_ks_ohne_alle_kanaele_ist_nan_mit_hinweis(md: Messdaten, ks: LokalesKs) -> None:
    nur_z = dataclasses.replace(md, cp={k: v for k, v in md.cp.items() if k[0] == "Vib Z"})
    au = werte_aus(nur_z)
    tab = erstelle_kennwerttabelle(
        [KennwertEingang(name="A", auswertung=au)], ("Vib Z", "Ref1"), ks=ks
    )
    z = tab.zeilen[0].zellen[0]
    assert z is not None and z.amplitude_lokal is not None
    assert all(math.isnan(w) for w in z.amplitude_lokal)
    assert z.n_punkte_lokal == 0
    assert HINWEIS_LOKAL_KANAL_FEHLT.format(name="A", referenz="Ref1") in tab.hinweise


def test_vergleich_job_reicht_ks_an_die_tabelle(
    md: Messdaten, ks: LokalesKs, monkeypatch: pytest.MonkeyPatch
) -> None:
    def lade(pfad: str) -> Geladen:
        daten = dataclasses.replace(md, herkunft=Herkunft(pfad=pfad, sha256=pfad))
        einstellung = Dateieinstellungen(
            bandbreite_hz=32.0,
            linien=dd.K,
            delta_f_hz=dd.DF_HZ,
            abtastfrequenz_hz=64.0,
            mittelung=None,
            punkte=dd.P,
            referenzen=(("Ref1", "N"),),
        )
        return Geladen(messdaten=daten, einstellungen=einstellung)

    monkeypatch.setattr(jobmodul, "lade_svd", lade)
    args = (["a", "b"], ["A", "B"], ["a", "b"], PAAR)
    mit = vergleich_job(*args, ks=ks)
    ohne = vergleich_job(*args)
    assert mit.tabelle.lokal is ks and ohne.tabelle.lokal is None
    # MAC bleibt im Ursprungs-KS und ändert sich durch ks nicht
    for m1, m2 in zip(mit.mac, ohne.mac, strict=True):
        assert np.array_equal(m1.matrix, m2.matrix, equal_nan=True)
    # Frequenzen/ζ unverändert
    z_mit, z_ohne = mit.tabelle.zeilen[0].zellen[0], ohne.tabelle.zeilen[0].zellen[0]
    assert z_mit is not None and z_ohne is not None
    assert z_mit.f_hz == z_ohne.f_hz and z_mit.amplitude == z_ohne.amplitude
    assert z_mit.amplitude_lokal is not None and z_ohne.amplitude_lokal is None
    # das Ergebnis geht weiter über die Prozessgrenze (pickle)
    zurueck = pickle.loads(pickle.dumps(mit))
    assert np.array_equal(zurueck.tabelle.lokal.drehung, ks.drehung)


def test_kennwerte_ks_messung_ohne_das_paar_laesst_die_spalte_leer(
    md: Messdaten, ks: LokalesKs
) -> None:
    ohne_referenz = dd.synthetische_messdaten(referenz=False)  # keine Kreuzspektren
    eingaenge = [
        KennwertEingang(name="A", auswertung=werte_aus(md)),
        KennwertEingang(name="B", auswertung=werte_aus(ohne_referenz)),
    ]
    tab = erstelle_kennwerttabelle(eingaenge, PAAR, ks=ks)
    for zeile in tab.zeilen:
        a, b = zeile.zellen
        assert b is None and a is not None and a.amplitude_lokal is not None


def test_kennwerte_ks_ohne_betragsmittel_wirft_valueerror(
    md: Messdaten, ks: LokalesKs, monkeypatch: pytest.MonkeyPatch
) -> None:
    echt = kennwertmodul.punktmittel_betrag

    def ohne_mittel(*a: object, **k: object) -> object:
        return dataclasses.replace(echt(*a, **k), mittel_betrag=None)  # type: ignore[arg-type]

    monkeypatch.setattr(kennwertmodul, "punktmittel_betrag", ohne_mittel)
    with pytest.raises(ValueError, match="kein Betragsmittel"):
        erstelle_kennwerttabelle(
            [KennwertEingang(name="A", auswertung=werte_aus(md))], ("Vib Z", "Ref1"), ks=ks
        )
