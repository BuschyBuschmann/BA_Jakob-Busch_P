r"""R-070: Lokales Koordinatensystem aus der Flächennormalen (FG-06, Etappe K1).

Konstruktion (FG-06 3.2, 4), Annahmen M12/M13 aus :class:`~.annahmen.AnnahmenStufe2`:

1. :math:`\vec n \leftarrow \vec n/\lVert\vec n\rVert`; :math:`\vec n \leftarrow -\vec n`, falls
   :math:`\vec n\cdot e_\mathrm{ref} < 0` (FG-03 5.1); Kennzeichen ``orientierung_unsicher``
   bei :math:`|\vec n\cdot e_\mathrm{ref}| < 0{,}1`.
2. :math:`a = x_g`, :math:`t = a - (a\cdot\vec n)\vec n`; ist :math:`\lVert t\rVert < \tau`
   (:data:`TANGENTIAL_MIN`), gilt :math:`a = y_g` (Kennzeichen ``tangentialachse_ersatz``).
3. :math:`e_{x'} = t/\lVert t\rVert`, :math:`e_{y'} = \vec n\times e_{x'}`, :math:`e_{z'} = \vec n`;
   :math:`R` hat diese Vektoren als **Zeilen** (passive Drehung, Komponententransformation).
   Option „Normale umkehren“: :math:`R \to \mathrm{diag}(1,-1,-1)\,R`.

Anwendung auf komplexe Komponenten ``(..., 3)`` im Ursprungs-KS: :math:`\hat v' = R\,D\,\hat v`
(erst :math:`D` aus M12, dann :math:`R`, FG-06 7); Orte: :math:`r' = R\,(r - r_{p_0})` (ohne
:math:`D`, Orte liegen schon im Geometrie-KS). Transformiert werden darf nur, was in der
Antwortkomponente **linear** ist (CP, CPH, H1); AP, √AP, ABS, H2, Hv und γ² nicht (FG-06 3.3).

Die Normale kommt unverändert aus :func:`.bezug3d.element_normalen` und
:func:`.bezug3d.punkt_normalen`. Eine nicht bestimmbare Normale ergibt ``ValueError``, nie eine
Ersatz-Identität.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from .annahmen import AnnahmeEintrag, AnnahmenStufe2, SchwellenStufe2
from .bezug3d import element_normalen, punkt_normalen
from .daten import ComplexArray, FloatArray

__all__ = [
    "DREHUNG_TOL",
    "NORMIERUNG_TOL",
    "TANGENTIAL_MIN",
    "LokalesKs",
    "drehe_nach_lokal",
    "drehe_nach_ursprung",
    "drehe_orte",
    "konstruiere_ks",
    "ks_am_punkt",
    "ks_schluessel",
]

#: Schwelle :math:`\tau` der Ersatzachse: ist :math:`\lVert t\rVert < \tau` (Projektion von
#: :math:`x_g`, entspricht einem Winkel < 5,74° zwischen Normale und :math:`x_g`), gilt
#: :math:`y_g`. Konvention ohne Beleg (FG-06 U1, Nutzerentscheidung 2026-12-16: fest).
TANGENTIAL_MIN = 0.1

#: Abweichung der Länge der Normalen von 1, ab der ein Hinweis „nicht normiert“ entsteht.
NORMIERUNG_TOL = 1e-6

#: Toleranz der Selbstprüfung :math:`\lVert R R^\top - I\rVert_\max`, :math:`|\det R - 1|`
#: (Rundungsniveau der Konstruktion ~1e-16; 1e-12 fängt nur echte Konstruktionsfehler).
DREHUNG_TOL = 1e-12

HINWEIS_M12 = "M12 Annahme: 3D-Komponenten liegen im Geometrie-KS (x'/y' am Gerät nicht bestätigt)"
HINWEIS_ERSATZ = (
    "Tangentialachse: Ersatzachse y_g, Fläche fast senkrecht zu x_g (‖t‖ < {tau:g}); "
    "x' und y' springen gegenüber Nachbarflächen"
)
HINWEIS_UNSICHER = (
    "orientierung_unsicher (|n·e_ref| < {g:g}): Seite der Normalen nicht belegt, "
    "Option „Normale umkehren“ prüfen"
)
HINWEIS_NICHT_NORMIERT = "Normale nicht normiert (Länge {laenge:.9g}): normiert"
HINWEIS_UMGEKEHRT = "Normale umgekehrt (Nutzerwahl): z' = -n, y' = -y'"
TEXT_KEIN_KS = "kein lokales KS am Punkt {punkt}: Punktnormale nicht bestimmbar"
TEXT_GRUND_KEIN_KS = (
    "(Punkt ohne Element, Normalensumme 0 oder entartetes Element); es gibt keine Ersatzrichtung"
)

_EINHEIT3 = np.eye(3)


@dataclass(frozen=True, kw_only=True, eq=False)
class LokalesKs:
    r"""Lokales Koordinatensystem :math:`(x', y', z')` mit :math:`z' = \vec n` (FG-06).

    Attributes
    ----------
    drehung : numpy.ndarray
        :math:`R` ``(3, 3)``, passiv: Zeilen sind :math:`e_{x'}, e_{y'}, e_{z'}` im Geometrie-KS;
        :math:`\hat v' = R\,\hat v`.
    d : numpy.ndarray
        :math:`D` ``(3, 3)`` aus M12 (Komponenten → Geometrie-KS), Voreinstellung :math:`I`.
        Komponenten werden mit :math:`R\,D` transformiert.
    normale : numpy.ndarray
        :math:`e_{z'}` ``(3,)`` im Geometrie-KS (ausgerichtet auf :math:`e_\mathrm{ref}`, bei
        ``umgekehrt`` negiert).
    punkt : int or None
        0-basierter Punktindex, an dem das KS gebildet wurde (``None`` bei reiner Konstruktion).
    label : int or None
        Label dieses Punkts, falls bekannt.
    ursprung_m : numpy.ndarray or None
        Ort :math:`r_{p_0}` des Punkts ``(3,)`` in m (Ursprung für :func:`drehe_orte`).
    umgekehrt : bool
        Option „Normale umkehren“ (FG-06 4, Formel 6).
    tangentialachse_ersatz : bool
        :math:`x'` aus :math:`y_g` statt :math:`x_g` gebildet.
    orientierung_unsicher : bool
        :math:`|\vec n\cdot e_\mathrm{ref}| < 0{,}1`: Seite der Normalen nicht belegt.
    hinweise : tuple of str
        Texte für die Oberfläche (u. a. „M12 Annahme“, solange M12 nicht bestätigt ist).
    annahmen : tuple of AnnahmeEintrag
        M12 und M13 mit Status (Sicherheitsgrad bleibt „plausibel“ bzw. „Annahme“).
    """

    drehung: FloatArray
    d: FloatArray
    normale: FloatArray
    punkt: int | None
    label: int | None
    ursprung_m: FloatArray | None
    umgekehrt: bool
    tangentialachse_ersatz: bool
    orientierung_unsicher: bool
    hinweise: tuple[str, ...]
    annahmen: tuple[AnnahmeEintrag, ...]

    @property
    def matrix(self) -> FloatArray:
        r"""Komponententransformation :math:`M = R\,D` ``(3, 3)`` (erst D, dann R)."""
        m: FloatArray = self.drehung @ self.d
        return m

    @property
    def text(self) -> str:
        """Kurztext für Beschriftungen: Punkt (Label) oder „aus Normale“."""
        if self.label is not None:
            return f"lokales KS an Punkt {self.label}"
        if self.punkt is not None:
            return f"lokales KS an Punkt-Index {self.punkt}"
        return "lokales KS"


def _pruefe_drehung(drehung: FloatArray) -> None:
    r"""Selbstprüfung: :math:`R R^\top = I`, :math:`\det R = +1` (FG-06 3.2)."""
    abw_orth = float(np.max(np.abs(drehung @ drehung.T - np.eye(3))))
    abw_det = abs(float(np.linalg.det(drehung)) - 1.0)
    if not (abw_orth <= DREHUNG_TOL and abw_det <= DREHUNG_TOL):
        raise ValueError(
            "lokales KS: Konstruktion keine eigentliche Drehung "
            f"(max|R·Rᵀ-I|={abw_orth:.3e}, |det R-1|={abw_det:.3e}, Toleranz {DREHUNG_TOL:g})"
        )


def konstruiere_ks(
    normale: npt.ArrayLike,
    *,
    annahmen2: AnnahmenStufe2 | None = None,
    schwellen2: SchwellenStufe2 | None = None,
    umkehren: bool = False,
    tangential_min: float = TANGENTIAL_MIN,
    punkt: int | None = None,
    label: int | None = None,
    ursprung_m: npt.ArrayLike | None = None,
) -> LokalesKs:
    r"""Baut :math:`R` aus einer Normalen nach FG-06 4 (Schritte 1 bis 3, Umkehr Formel 6).

    Parameters
    ----------
    normale : array_like
        Normale ``(3,)`` im Geometrie-KS (wird normiert und auf :math:`e_\mathrm{ref}`
        ausgerichtet).
    annahmen2 : AnnahmenStufe2, optional
        :math:`e_\mathrm{ref}` (M13) und :math:`D` (M12); Voreinstellung wie dort.
    schwellen2 : SchwellenStufe2, optional
        ``orientierung_min`` für ``orientierung_unsicher`` (Voreinstellung 0,1).
    umkehren : bool
        :math:`R \to \mathrm{diag}(1,-1,-1)\,R` (Option „Normale umkehren“).
    tangential_min : float
        Schwelle :math:`\tau` der Ersatzachse (Voreinstellung :data:`TANGENTIAL_MIN`).
    punkt, label, ursprung_m : optional
        Herkunft des KS (nur Beschriftung und :func:`drehe_orte`).

    Raises
    ------
    ValueError
        Normale nicht ``(3,)``, nicht endlich oder Länge 0.
    """
    annahmen2 = annahmen2 if annahmen2 is not None else AnnahmenStufe2()
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    n = np.asarray(normale, dtype=np.float64)
    if n.shape != (3,) or not np.all(np.isfinite(n)):
        raise ValueError(f"Normale muss ein endlicher 3-Vektor sein: Form {n.shape}, Wert {n}")
    laenge = float(np.linalg.norm(n))
    if not laenge > 0.0:
        raise ValueError("Normale hat die Länge 0: kein lokales KS")
    hinweise: list[str] = []
    if abs(laenge - 1.0) > NORMIERUNG_TOL:
        hinweise.append(HINWEIS_NICHT_NORMIERT.format(laenge=laenge))
    n = n / laenge
    projektion = float(n @ annahmen2.e_ref_vektor)
    if projektion < 0.0:
        n = -n
    unsicher = abs(projektion) < schwellen2.orientierung_min
    ersatz = False
    t = _EINHEIT3[0] - float(_EINHEIT3[0] @ n) * n
    laenge_t = float(np.linalg.norm(t))
    if laenge_t < tangential_min:
        # y_g fällt nie ebenfalls aus: ‖t_x‖² + ‖t_y‖² = 2 - (n_x² + n_y²) ≥ 1 (FG-06 3.2)
        ersatz = True
        t = _EINHEIT3[1] - float(_EINHEIT3[1] @ n) * n
        laenge_t = float(np.linalg.norm(t))
    e_x = t / laenge_t
    e_y = np.cross(n, e_x)
    drehung = np.vstack([e_x, e_y, n])
    if umkehren:
        drehung = np.diag([1.0, -1.0, -1.0]) @ drehung
    _pruefe_drehung(drehung)
    if ersatz:
        hinweise.append(HINWEIS_ERSATZ.format(tau=tangential_min))
    if unsicher:
        hinweise.append(HINWEIS_UNSICHER.format(g=schwellen2.orientierung_min))
    if umkehren:
        hinweise.append(HINWEIS_UMGEKEHRT)
    eintraege = tuple(e for e in annahmen2.eintraege() if e.nr in ("M12", "M13"))
    if any(e.nr == "M12" and e.ist_annahme for e in eintraege):
        hinweise.append(HINWEIS_M12)
    ursprung = None if ursprung_m is None else np.asarray(ursprung_m, dtype=np.float64)
    return LokalesKs(
        drehung=drehung,
        d=annahmen2.drehung,
        normale=drehung[2].copy(),
        punkt=punkt,
        label=label,
        ursprung_m=ursprung,
        umgekehrt=umkehren,
        tangentialachse_ersatz=ersatz,
        orientierung_unsicher=unsicher,
        hinweise=tuple(hinweise),
        annahmen=eintraege,
    )


def ks_am_punkt(
    koordinaten_m: npt.ArrayLike,
    elemente: Sequence[Sequence[int]],
    punkt: int,
    *,
    annahmen2: AnnahmenStufe2 | None = None,
    schwellen2: SchwellenStufe2 | None = None,
    umkehren: bool = False,
    label: int | None = None,
) -> LokalesKs:
    r"""Lokales KS am Punkt ``punkt`` aus der Elementnormalen des Netzes (FG-06 L2, L3).

    Nutzt :func:`.bezug3d.element_normalen` und :func:`.bezug3d.punkt_normalen` unverändert
    (flächengewichtet, ausgerichtet auf :math:`e_\mathrm{ref}`).

    Parameters
    ----------
    koordinaten_m : array_like
        Punktkoordinaten ``(P, 3)`` in m im Geometrie-KS.
    elemente : sequence of sequence of int
        Elemente (Indexbasis nach M14).
    punkt : int
        0-basierter Punktindex.
    annahmen2, schwellen2 : optional
        Wie bei :func:`konstruiere_ks` (``e_ref``, ``D``, Indexbasis, Schwellen der Normalen).
    umkehren : bool
        Option „Normale umkehren“.
    label : int, optional
        Label des Punkts für Beschriftungen.

    Raises
    ------
    ValueError
        Punkt außerhalb, ungültige Elemente oder keine bestimmbare Punktnormale (Punkt ohne
        Element, Normalensumme 0, entartetes Element): „kein lokales KS“ mit den Hinweisen
        von :func:`.bezug3d.punkt_normalen`; es gibt keine Ersatz-Identität.
    """
    annahmen2 = annahmen2 if annahmen2 is not None else AnnahmenStufe2()
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    x = np.asarray(koordinaten_m, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 3:
        raise ValueError(f"koordinaten_m (P, 3) erwartet: {x.shape}")
    if isinstance(punkt, bool) or not 0 <= int(punkt) < x.shape[0]:
        raise ValueError(f"Punkt {punkt} existiert nicht (0 … {x.shape[0] - 1})")
    punkt = int(punkt)
    en = element_normalen(
        x,
        elemente,
        e_ref=annahmen2.e_ref_vektor,
        index_basis=annahmen2.elemente_index_basis,
        orientierung_min=schwellen2.orientierung_min,
        entartet_rel=schwellen2.entartet_rel,
    )
    n_p, hinweise_p = punkt_normalen(x.shape[0], en)
    if not np.all(np.isfinite(n_p[punkt])):
        punkt_text = str(label) if label is not None else f"Index {punkt}"
        raise ValueError(
            f"{TEXT_KEIN_KS.format(punkt=punkt_text)} {TEXT_GRUND_KEIN_KS}"
            + (f": {'; '.join(hinweise_p)}" if hinweise_p else "")
        )
    return konstruiere_ks(
        n_p[punkt],
        annahmen2=annahmen2,
        schwellen2=schwellen2,
        umkehren=umkehren,
        punkt=punkt,
        label=label,
        ursprung_m=x[punkt],
    )


def ks_schluessel(ks: LokalesKs | None) -> tuple[int | None, bool] | None:
    """Vergleichbarer Schlüssel eines KS für Eingabestempel: ``(Punktindex, umgekehrt)``.

    ``None`` ohne KS. Zwei KS mit demselben Schlüssel gehören, bei derselben Datei und denselben
    Annahmen, zur selben Rechnung (Ansicht 6: „Ergebnis veraltet“).
    """
    return None if ks is None else (ks.punkt, ks.umgekehrt)


def _auf_letzte_achse(v: npt.ArrayLike, achse: int) -> ComplexArray:
    feld = np.asarray(v, dtype=np.complex128)
    if feld.ndim == 0 or feld.shape[achse] != 3:
        raise ValueError(f"Achse {achse} muss die Länge 3 haben (X, Y, Z): {feld.shape}")
    moved: ComplexArray = np.moveaxis(feld, achse, -1)
    return moved


def drehe_nach_lokal(v: npt.ArrayLike, ks: LokalesKs, *, achse: int = -1) -> ComplexArray:
    r"""Komponenten im Ursprungs-KS → lokales KS: :math:`\hat v' = R\,D\,\hat v`.

    Wirkt auf Real- und Imaginärteil getrennt (komplexes Spektrum, nie nur der Betrag). Die
    Einheit bleibt erhalten. Eine NaN in einer Komponente macht alle drei lokalen Komponenten
    dieses Punkts NaN (FG-06 RF-L5g; :func:`numpy.einsum` ohne BLAS, :math:`0\cdot\mathrm{NaN}`
    ist NaN).

    Parameters
    ----------
    v : array_like
        Komplexe Komponenten; ``achse`` hat die Länge 3 (X, Y, Z).
    ks : LokalesKs
        Lokales KS (nutzt :attr:`LokalesKs.matrix`).
    achse : int
        Komponentenachse (Voreinstellung die letzte; ``(P, 3, K)`` hat ``achse=1``).

    Raises
    ------
    ValueError
        Komponentenachse nicht der Länge 3.
    """
    letzte = _auf_letzte_achse(v, achse)
    lokal = np.einsum("ij,...j->...i", ks.matrix, letzte)
    return np.ascontiguousarray(np.moveaxis(lokal, -1, achse), dtype=np.complex128)


def drehe_nach_ursprung(v_lokal: npt.ArrayLike, ks: LokalesKs, *, achse: int = -1) -> ComplexArray:
    r"""Umkehrung von :func:`drehe_nach_lokal`: :math:`\hat v = (R\,D)^\mathsf T\hat v'`.

    Raises
    ------
    ValueError
        Komponentenachse nicht der Länge 3.
    """
    letzte = _auf_letzte_achse(v_lokal, achse)
    ursprung = np.einsum("ij,...j->...i", ks.matrix.T, letzte)
    return np.ascontiguousarray(np.moveaxis(ursprung, -1, achse), dtype=np.complex128)


def drehe_orte(
    x_m: npt.ArrayLike, ks: LokalesKs, *, ursprung_m: npt.ArrayLike | None = None
) -> FloatArray:
    r"""Orte ``(P, 3)`` in m ins lokale KS: :math:`r' = R\,(r - r_{p_0})` (nur :math:`R`, ohne D).

    Parameters
    ----------
    x_m : array_like
        Orte ``(P, 3)`` im Geometrie-KS in m.
    ks : LokalesKs
        Lokales KS.
    ursprung_m : array_like, optional
        Ursprung :math:`r_{p_0}` ``(3,)``; Voreinstellung der Ort des KS-Punkts
        (:attr:`LokalesKs.ursprung_m`), ohne diesen der Nullpunkt (:math:`r' = R\,r`).

    Raises
    ------
    ValueError
        Orte nicht ``(P, 3)`` oder Ursprung nicht ``(3,)``.
    """
    x = np.asarray(x_m, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 3:
        raise ValueError(f"Orte (P, 3) erwartet: {x.shape}")
    if ursprung_m is not None:
        r0 = np.asarray(ursprung_m, dtype=np.float64)
    elif ks.ursprung_m is not None:
        r0 = ks.ursprung_m
    else:
        r0 = np.zeros(3)
    if r0.shape != (3,):
        raise ValueError(f"Ursprung (3,) erwartet: {r0.shape}")
    gedreht: FloatArray = (x - r0) @ ks.drehung.T
    return gedreht
