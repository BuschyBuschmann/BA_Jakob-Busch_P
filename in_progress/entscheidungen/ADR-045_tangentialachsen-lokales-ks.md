# ADR-045: Tangentialachsen des lokalen Koordinatensystems und Variante E (ein KS für alle Punkte)

**Datum:** 2026-12-16 · **Status:** angenommen (Nutzer, 2026-12-16, Freigabe FG-06 mit L1 bis L6). Orientierung x/y (M12) am Gerät nicht bestätigt.
**Bezug:** R-070, FG-06 (`in_progress/fachgrundlagen/FG-06_lokales-koordinatensystem.md`, Abschnitte 3.2 und 8), Plan `in_progress/planung/2026-12-16_B2_plan-lokales-ks.md` (Abschnitt 10, ADR-A), Laborbuch `2026-12-16_b2-lokales-ks-kern`

## Kontext
R-070: Die z-Achse des lokalen Systems ist die Flächennormale am gewählten Punkt, x und y liegen tangential. Die Normale legt R nur bis auf eine Drehung um n fest; die Tangentialachsen müssen gewählt werden. Das PSV-Verhalten ist nicht belegt (FG-06 L2: Handbuch und Basic Engine Manual beschreiben keine Achsenwahl eines lokalen Normalen-KS). Daneben ist zu entscheiden, ob ein System für alle Punkte gilt oder je Punkt eines. Beides sind getrennte Entscheidungen: Variante E/P betrifft die **Anzahl** der Systeme, die Achsenwahl die **Drehung um n** (Plan Abschnitt 10).

## Betrachtete Alternativen
Achswahl (FG-06 Abschnitt 8, L2):

| Alternative | Vorteile | Nachteile |
|---|---|---|
| x' = auf die Tangentialebene projizierte globale x-Achse, Ersatzachse y_g bei kleiner Projektion (Schwelle τ = 0,1) | eindeutig, stetig bis auf die Singularität, z' = n, rechtshändig; Betrag von v'_z und |v'_x|²+|v'_y|² invariant | Sprung von R (Drehung um n) an Flächen fast senkrecht zu x_g; τ ist Konvention ohne Beleg (U1) |
| kürzeste Drehung z_g nach n (Rodrigues) | stetig | singulär bei n = −z_g; Achsen hängen vom Weg ab |
| nutzerdefinierte Richtung oder PSV-Konvention | wählbar, wäre PSV-konform | PSV-Konvention nicht belegt; höherer Bedienaufwand |

Anzahl der Systeme (FG-06 L1):

| Alternative | Vorteile | Nachteile |
|---|---|---|
| Variante E: ein R(n_p0) für alle Punkte | Wortlaut R-070 (ein Messpunkt, ein System); R vertauscht mit dem komplexen Punktmittel; MAC bei gleichem R invariant | am Nachbarpunkt bleibt die Normalenbewegung nicht rein z' (Beispiel Kugel: v' = (0,148; 0,090; 0,985)) |
| Variante P: je Punkt R_p(n_p) | jeder Punkt hat sein System; entspricht der Zerlegung FG-03 5.2 plus x', y' | kein einzelner Bezugspunkt; Betragsmittel und MAC brauchen gleiche R_p in A und B |

## Entscheidung
- Variante E (L1): ein lokales System am gewählten Punkt für alle Punkte.
- Tangentialachse x' = Projektion der globalen x-Achse; Ersatzachse y_g, wenn ‖t‖ < τ (τ = 0,1, entspricht ϑ_x < 5,74°); Kennzeichen `tangentialachse_ersatz`. Die Schwelle τ ist fest (Nutzerentscheidung 2026-12-16).
- Normalenquelle: Elementnormalen der Datei (L3); Option „Normale umkehren“ (L6), Umkehr = diag(1,−1,−1)·R.
- Umfang: CPH, H1, CP, Schwingform, Animation, Ellipse, Amplituden je Komponente (L4); Sicherheitsgrad „plausibel“ mit Hinweis „M12 Annahme“ bis zum Gerätetest (L5).

## Begründung
FG-06 Abschnitt 3.2 (Herleitung mit Beweis, dass y_g nie ebenfalls ausfällt: ‖t_y‖² ≥ 1 − τ² > 0,99). Die Projektion von x_g ist die einfachste eindeutige Wahl ohne belegte PSV-Konvention; die kürzeste Drehung wäre bei n = −z_g singulär. Variante E folgt dem Wortlaut von R-070. Entscheidung L1 bis L6 vom Nutzer freigegeben.

## Konsequenzen
- Die Orientierung x/y entspricht nur einer Annahme (M12; nur z ist indiziert). Hardwaretest mit Prüfkörper bekannter Neigung liegt beim Nutzer; bis dahin nicht bestätigt, keine PSV-Referenz für das lokale KS.
- R springt an Flächen fast senkrecht zu x_g; Beträge bleiben invariant.
- Normalenfehler (bis ca. 2° an Randpunkten) verfälschen die tangentialen Komponenten bis ca. 3,8 % von |v'_z|.
- Literaturbeleg für die Orthonormalbasis fehlt (RA-1).
- Thesis: Kapitel 4.4 (Auswertung und Darstellung).
