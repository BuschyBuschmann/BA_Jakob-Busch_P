# Belege zu Anhang E „COM-Schnittstelle“ (Paket K1b, Stand 2026-12-22)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_e.tex`. Pfade relativ zu `in_progress/`. Der Inhalt stammt aus den Abschnitten 4.1 und 4.2 (Stand vor K1b) und ist bis auf Überleitungen wörtlich übernommen. Die Belegzeilen stehen weiter in den Belegdateien dieser Abschnitte (Ordner `thesis/`) und sind für diesen Anhang nicht neu geprüft; Abschnittsnummern dort beziehen sich auf den Stand vor K1b.
`\belegfehlt` im Anhang: 2.

| Abschnitt | ausgelagert aus | Tabellen, Abbildungen | Belegdatei | Stelle dort |
|---|---|---|---|---|
| E.1 Objektmodell | 4.1.1 | `tab:com-objekte` | `04_1_com_schnittstelle_belege.md` | 4.1.1 |
| E.2 Bindung, Meldungen und Schnittstellenversionen | 4.1.3 | – | `04_1_com_schnittstelle_belege.md` | 4.1.3 |
| E.3 Nicht lesbare Felder | 4.1.4 | `tab:com-felder` | `04_1_com_schnittstelle_belege.md` | 4.1.4 |
| E.4 Beobachtungen zu Polytec File Access | 4.1.5 | – | `04_1_com_schnittstelle_belege.md` | 4.1.5 |
| E.5 Bewertung der Schnittstelle | 4.1.6 | `tab:com-bewertung` | `04_1_com_schnittstelle_belege.md` | 4.1.6 |
| E.6 Betriebsarten und Schreibfreigaben | 4.2.1, 4.2.6 | `tab:ansteuerung-betriebsarten` | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.1, 4.2.6 |
| E.7 Zustände, Messablauf und Messprotokoll | 4.2.2 | `tab:ansteuerung-zustaende`, Schritte M1 bis M12 | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.2 |
| E.8 Fehlerarten und Benachrichtigung | 4.2.3 | – | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.3 |
| E.9 Skript-Schnittstelle | 4.2.4 | – | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.4; Nachzug TH-NACHZUG-1 |
| E.10 Abgleich der Frequenzachse | 4.2.5 | `tab:ansteuerung-achse` | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.5 |
| E.11 Phasenwechsel vor dem Einschalten des Generators | 4.2.6 | – | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.6 (ADR-037) |

## Nicht belegt

Typen der Objekttabelle nicht je Themendatei der CHM gegengelesen; Zuordnung der Schnittstellenversionen (I5).

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- Verweise auf `sec:val-datenweg` und `sec:erprobung-geraetestand` umgestellt.

## Nachtrag FINAL-TH-1 (2026-12-29)

Geht den Angaben oben vor.

- `\belegfehlt` jetzt 0. Tabelle `tab:com-objekte` je Zeile gegen `analysen/polytec-chm-text/basic-engine-manual/PSV/` gelesen: `AcquisitionInstance.md` (GetApplication, IsRunning, nicht für Desktop-Versionen), `PresentationInstance.md`, `Application.md` (Version, Mode, Documents, Settings, Acquisition, SuppressMessagesForAutomation), `Acquisition.md` (State, ScanEx, Stop, ScanFileName, ActiveProperties), `Settings.md` (Load, Save), `AcquisitionProperties.md` (General, Average, Fft, Channels, Vibrometers, Generators, Trigger).
- Cast-Empfehlung: `IApplication5.md`, `IExporter.md`, `POLYWAVEFORMSLib/IWaveform.md`, `PSV/GeneratorAcqProperties.md` (Waveform liefert das Basisobjekt), `_Konzept/Access_to_Interfaces.md`. Halbsatz „der nur die neuere Schnittstelle bietet“ (Exporter) nicht belegt, gestrichen.
- Achsenabgleich: Commit 8497183 nur noch im Kommentar.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Anlauffrist und Pflichtgrenze | ADR-059, ADR-060 |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Nummerierung und Wortlaut angepasst; Satz zur ausstehenden Bestätigung als sachliche Aussage formuliert.

## FINAL-TH-6 (2026-12-30)

Messablauf um Generatorprüfung vor und nach dem Scan ergänzt: ablauf/steuerung.py.
