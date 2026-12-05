# Wintersport-Kalender 2026/27

Saisonübersicht Weltcup Alpin, Skispringen, Nordische Kombination und Biathlon (inkl. Weltmeisterschaften), zum Anschauen und Ausdrucken (A4 quer).

- Seite: `index.html` (GitHub Pages)
- PDF: `Wintersport-Kalender-2026-27.pdf`
- CSV im Pivot-Format: `Skiweltcup-Uebersicht-2026-27.csv`

## Aktualisieren

Die Termine liegen in `daten/*.json`. Nach einer Änderung neu bauen:

    python3 daten/build.py . 2026-12-05   # zweites Argument = Stichtag für "vergangen"/"heute"

Ohne Stichtag nimmt das Skript das heutige Datum.
