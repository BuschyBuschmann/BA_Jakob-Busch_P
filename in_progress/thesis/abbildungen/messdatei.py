"""Abbildungen aus der Beispieldatei: Spektrum, FRF, Spitzen, Schwingform, Kohärenzkarte.

Gezeichnet wird mit den Zeichenfunktionen des Pakets (``ldv_automation.darstellung``,
``THESIS_STIL``), also mit denselben Funktionen wie in der Oberfläche. Das Skript wählt nur
Kanalpaar, Achsenausschnitt und Frequenzlinie; es rechnet nichts Neues.

Aufruf (aus dem Repo, mit der Umgebung der Software)::

    software/.venv/bin/python in_progress/thesis/abbildungen/messdatei.py [messdatei.svd]

Ausgabe neben dem Skript: ``spektrum.pdf``, ``frf.pdf``, ``spitzen.pdf``, ``schwingform.pdf``,
``kohaerenzkarte.pdf`` und ``messdatei_manifest.json`` (SHA-256 der Messdatei, Git-Hash und
-Zustand, Parameter, Zahlen für die Bildunterschriften). Die Messdatei wird nur gelesen.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))

from gemeinsam import REPO, relativ, schreibe_manifest, speichere_pdf  # noqa: E402

from ldv_automation.auswertung.laden import lade_svd  # noqa: E402
from ldv_automation.auswertung.qualitaet import kohaerenzkarte_aus  # noqa: E402
from ldv_automation.darstellung.achsen import AchsenOptionen, Bereich  # noqa: E402
from ldv_automation.darstellung.auswahl import (  # noqa: E402
    PaarCache,
    frf_daten,
    gesamtband,
    schwingform_daten,
    spektrum_daten,
    spitzen_daten_frf,
)
from ldv_automation.darstellung.bild import neue_figure  # noqa: E402
from ldv_automation.darstellung.frf import FrfOptionen, zeichne_frf  # noqa: E402
from ldv_automation.darstellung.qualitaet import (  # noqa: E402
    KartenOptionen,
    zeichne_kohaerenzkarte,
)
from ldv_automation.darstellung.schwingform import (  # noqa: E402
    SchwingformOptionen,
    bildgroesse_schwingform,
    zeichne_schwingform,
)
from ldv_automation.darstellung.spektrum import SpektrumOptionen, zeichne_spektrum  # noqa: E402
from ldv_automation.darstellung.spitzen import SpitzenOptionen, zeichne_spitzen  # noqa: E402
from ldv_automation.darstellung.stil import THESIS_STIL  # noqa: E402

MESSDATEI = REPO / "Input" / "20261012_ref_Mitte.svd"
ANTWORT, REFERENZ = "Vib Z", "Ref1"
AUSSCHNITT_HZ = (50.0, 300.0)
"""Frequenzausschnitt der Spitzen-Abbildung (dort liegen die höchsten Spitzen)."""
FORM_HZ = 160.625
"""Linie der Schwingform: zweithöchste Spitze des Paars, eine deutliche Knotenlinie."""
KOHAERENZ_SKALA_AB = 0.25
KOHAERENZ_HZ = 440.625
"""Linie der Kohärenzkarte: 20 Punkte mit einem Leistungsanteil unter 0,9 (FG-09, Abschnitt 5)."""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Abbildungen aus der Beispieldatei")
    parser.add_argument("messdatei", nargs="?", type=Path, default=MESSDATEI)
    datei: Path = parser.parse_args(argv).messdatei.resolve()
    geladen = lade_svd(datei)
    daten = geladen.messdaten
    cache = PaarCache(daten, annahmen=geladen.annahmen)
    stil = THESIS_STIL
    zahlen: dict[str, object] = {
        "punkte": daten.anzahl_punkte,
        "linien": daten.anzahl_linien,
        "delta_f_hz": daten.delta_f_hz,
        "paar": f"{ANTWORT}/{REFERENZ}",
    }
    dateien: list[Path] = []

    # Spektrum: Betragsmittel |CPH|, zwei Komponenten (Z aus der Ebene, X in der Ebene)
    sd = spektrum_daten(daten, cache, punkt=None, komponenten=("X", "Z"), groesse="kohaerent")
    z = zeichne_spektrum(
        neue_figure(stil, (6.0, 3.1)),
        sd,
        SpektrumOptionen(achsen=AchsenOptionen(y={"betrag": Bereich(2e-7, 1e-2)})),
        stil,
    )
    zahlen["spektrum_mittel"] = sd.mittelformel
    dateien.append(speichere_pdf(z.figure, "spektrum", datei))

    # Übertragungsfunktion: |H1| und Kohärenz, jeweils Mittel über die Punkte
    fd = frf_daten(cache, ANTWORT, REFERENZ, punkt=None)
    z = zeichne_frf(neue_figure(stil, (6.0, 4.0)), fd, FrfOptionen(h2=False), stil)
    for ax in z.achsen:  # Hinweis zur Mittelung von γ² steht in der Bildunterschrift
        for text in ax.texts:
            if "arithmetisches Mittel" in text.get_text():
                text.set_visible(False)
    dateien.append(speichere_pdf(z.figure, "frf", datei))

    # Spitzen: Suche über die ganze Achse, gezeigt ist der Ausschnitt
    band = gesamtband(daten.frequenz_hz)
    pd = spitzen_daten_frf(cache, ANTWORT, REFERENZ, baender=band)
    wahl = min(range(len(pd.spitzen)), key=lambda n: abs(pd.spitzen[n].f_sp_hz - FORM_HZ))
    pd = spitzen_daten_frf(cache, ANTWORT, REFERENZ, baender=band, gewaehlt=wahl)
    im_bild = sum(AUSSCHNITT_HZ[0] <= s.f_sp_hz <= AUSSCHNITT_HZ[1] for s in pd.spitzen)
    z = zeichne_spitzen(
        neue_figure(stil, (6.0, 3.9)),
        replace(pd, baender=()),  # das Band ist die ganze Achse und sagt im Bild nichts aus
        SpitzenOptionen(achsen=AchsenOptionen(frequenz=Bereich(*AUSSCHNITT_HZ))),
        stil,
    )
    zahlen["spitzen_gesamt"] = len(pd.spitzen)
    zahlen["spitzen_im_ausschnitt"] = im_bild
    for eintrag in z.hilfsobjekte["legende"].get_texts():
        if eintrag.get_text() == f"Spitzen ({len(pd.spitzen)})":
            eintrag.set_text(f"Spitzen ({im_bild} von {len(pd.spitzen)})")
    zahlen["spitze_gewaehlt_hz"] = pd.spitzen[wahl].f_sp_hz
    zahlen["ausschnitt_hz"] = list(AUSSCHNITT_HZ)
    dateien.append(speichere_pdf(z.figure, "spitzen", datei))

    # Betriebsschwingform: Komponente Z, Phase relativ zum Bezugspunkt
    sf = schwingform_daten(daten, cache, FORM_HZ, komponente="Z", referenz=REFERENZ)
    groesse = bildgroesse_schwingform(sf, breite_cm=11.5)
    z = zeichne_schwingform(
        neue_figure(stil, groesse),
        sf,
        SchwingformOptionen(
            darstellung="phase_relativ",
            punktlabels=False,
            spitzen_kennzeichen=tuple(pd.spitzen[wahl].kennzeichen),
        ),
        stil,
    )
    zahlen["schwingform_linie_hz"] = sf.f_hz
    zahlen["schwingform_bezug_label"] = z.hilfsobjekte.get("bezug_label")
    zahlen["schwingform_unter_gamma2_min"] = z.hilfsobjekte.get("anzahl_unsicher")
    dateien.append(speichere_pdf(z.figure, "schwingform", datei))

    # Kohärenzkarte: kohärenter Leistungsanteil aller drei Richtungen je Punkt
    karte = kohaerenzkarte_aus(
        daten,
        cache.paar(ANTWORT, REFERENZ),
        (ANTWORT, REFERENZ),
        KOHAERENZ_HZ,
        annahmen=geladen.annahmen,
    )
    z = zeichne_kohaerenzkarte(
        neue_figure(stil, (4.53, 6.3)), karte, KartenOptionen(punktlabels=False), stil
    )
    for sammlung in z.achsen[0].collections:  # Grauskala auf den belegten Bereich (Minimum 0,287)
        if sammlung.get_array() is not None:
            sammlung.set_clim(KOHAERENZ_SKALA_AB, 1.0)
    leiste = z.hilfsobjekte["farbleiste"]
    leiste.set_ticks([0.4, 0.6, 0.8, 1.0], labels=["0,4", "0,6", "0,8", "1"])
    z.hilfsobjekte["angaben"].set_visible(False)  # Angaben stehen in der Bildunterschrift
    s = karte.zusammenfassung
    zahlen["kohaerenz_linie_hz"] = karte.f_hz
    zahlen["kohaerenz_median"] = s.median
    zahlen["kohaerenz_minimum"] = s.minimum
    zahlen["kohaerenz_minimum_label"] = s.label_minimum
    zahlen["kohaerenz_unter_grenze"] = s.n_unter
    zahlen["kohaerenz_grenze"] = karte.kohaerenz_min
    dateien.append(
        speichere_pdf(z.figure, "kohaerenzkarte", datei, zuschneiden=True)
    )

    schreibe_manifest("messdatei", Path(__file__), dateien, zahlen, quellen=[datei])
    print("\n".join(relativ(d) for d in dateien))
    return 0


if __name__ == "__main__":
    sys.exit(main())
