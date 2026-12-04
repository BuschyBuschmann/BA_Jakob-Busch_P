# 2026-12-04 – Antworten von Daniel und Florian: Anregungspegel, Vorher/Nachher, Lagerung

**Art:** Betreuertermin
**Paket/Bezug:** Lastenheft O17, O16 (offen), R-058, R-092; TODO 3b (Fragen an Daniel/Florian)
**Commit:** aa728c7
**Beteiligt:** Jakob Busch, Daniel, Florian (Betreuer)

## Ziel
Antworten auf die offenen Fragen zu Anregungspegel, Vorher/Nachher-Vergleich und Lagerung festhalten.

## Vorgehen
Antworten der Betreuer auf die gesammelten Fragen (Fragenliste vom 03.12.), von Jakob wiedergegeben. Ob schriftlich oder mündlich, ist nicht festgehalten.

## Ergebnis

| Frage | Antwort |
|---|---|
| Linearitätsprüfung / Anregungspegel | Nicht unbedingt nötig. Die Systemlinearität eines einzelnen Tests lässt sich über die Kohärenz bestimmen. Das Vibrometer ist sehr sensitiv (Auslenkungen im Mikro- bis Nanometerbereich); bis auf Ausnahmefälle bringt ein höherer Anregungspegel als für ein klares Signal nötig keinen Nutzen. Eine Pegelreihe zur Linearitätsprüfung wäre kein großer Aufwand, daher „gerne“. Zahl der Pegel, Bereich und Wiederholung wurden nicht genannt. |
| Vorher/Nachher (O17) | Es werden keine zeitlichen Unterschiede betrachtet, sondern unterschiedliche Konfigurationen. Eine Auswertefunktion, die zwei Messungen an bestimmten Parametern ideal vergleicht, wäre im konkreten Fall praktisch. |
| Lagerung | Abhängig von den abzubildenden Randbedingungen; alles kann vorkommen: Aufhängung, Einspannung an einer oder mehreren Seiten, Struktur steht oder liegt auf etwas. Kein festes Kriterium. |

## Verifikation
Wiedergabe der Antworten durch Jakob; nicht gegengeprüft.

## Probleme und verworfene Ansätze
–

## Offene Punkte
- Nicht beantwortet: Amplitudengrenzen (O16), Laserregeln, Prüflingsmasse. Die Probe-Anregung (R-092) bleibt bis O16 gesperrt.
- Pegelreihe zur Linearitätsprüfung: ob und in welcher Form (Pegelzahl, Bereich, Wiederholung) ist nicht festgelegt.
- Vorher/Nachher: Welche Parameter verglichen werden, ist nicht festgelegt. Bezug zur Vergleichsfunktion R-058 (bis 3 Messungen) klären.
- Lagerung: kein Kriterium, die Software darf daher keine Lagerung voraussetzen.

## Thesis-Bezug
3.4 Anforderungen; 4.4 Auswertung und Darstellung (Vergleich); 5.3 Erprobung (Anregungspegel, Lagerung).
