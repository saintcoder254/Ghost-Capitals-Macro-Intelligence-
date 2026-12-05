# Forex Factory manual calendar workflow

## Access model
Forex Factory is used as a human-consulted calendar reference. This project does not scrape its pages, call undocumented endpoints, or automatically download its calendar. The operator must use the site's own permitted export/download option, if available, and import the resulting CSV locally. Check the publisher's current terms and obtain permission before any automated or redistributed use.

## Import
1. Consult Forex Factory: https://www.forexfactory.com/calendar
2. Export/download the calendar using a method the site explicitly provides and permits.
3. Save the file locally as a CSV.
4. Run from the repository root:

```bash
python -m worker.import_forexfactory path/to/calendar.csv --captured-at 2026-12-05T10:00:00Z
```

Replace the timestamp with the actual time the file was downloaded. The importer writes `data/manual_calendar_events.json` and appends eligible consensus observations to `data/consensus_archive.json`.

## CSV fields
The importer recognises common columns: Date, Currency, Impact, Event, Actual, Forecast, Previous. It also recognises optional `observation_date`, `release_date_iso`, and `unit` columns.

For consensus archive records, `observation_date` must identify the statistical period (for example, YYYY-MM-01 for a monthly series), and `release_date_iso` must be a timezone-aware ISO timestamp with an offset or Z. A date-only calendar field is not enough to prove that consensus was captured before release. Rows without these fields may still appear as calendar events but will not pass the consensus archive validator.

## Integrity rules
- Do not backdate `captured_at`; use the real download time.
- Do not use a forecast captured after the release as pre-release consensus.
- Verify units, period mapping and event identity before relying on imported values.
- Forex Factory figures are stored as manually imported, source-attributed reference data. Official agency releases remain the authority for actual values.
- A model-generated baseline is not a market consensus estimate.
- Historical surprise frequencies are not event-specific probabilities.

## Automated worker
The scheduled worker reads `data/manual_calendar_events.json` when present and merges those events into the dashboard snapshot. GitHub Actions does not fetch Forex Factory data. To update this feed, repeat the manual export/import workflow and commit the generated JSON files through an authorised repository workflow.
