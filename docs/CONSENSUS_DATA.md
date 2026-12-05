# Consensus data ingestion contract

## Why this exists
Official statistical agencies publish actual observations and release schedules, but generally do not publish the economist-consensus estimate that the market was using immediately before a release. The project therefore keeps actuals and consensus separate.

## Supported archive format
Populate `data/consensus_archive.json` with records shaped like this example. The numbers and URL below are illustrative placeholders, not real market data.

```json
[
  {
    "series_id": "CPIAUCSL",
    "observation_date": "2026-10-01",
    "release_date": "2026-11-12T13:30:00Z",
    "consensus_value": 337.4,
    "unit": "index",
    "contributor_count": 24,
    "captured_at": "2026-11-12T12:00:00Z",
    "source": "Named licensed consensus provider",
    "source_url": "https://provider.example/research/item",
    "actual_value": null,
    "actual_source_url": null
  }
]
```

Replace every illustrative value with a genuine record from a source whose licence permits storage and use. The `captured_at` timestamp must be earlier than the scheduled release timestamp. Use UTC ISO-8601 timestamps. Store the provider's exact unit and period.

After release, the worker can join the actual from the FRED observation for the same series and observation period. For research-grade first-release analysis, populate `actual_value` and `actual_source_url` from the first official release and retain later revisions separately; FRED history can contain revised values.

## Provider integration
No consensus vendor credential or licensed consensus feed is currently configured. Do not scrape paywalled terminals, copy unauthorised data, or substitute the model's own baseline forecast for consensus. When a licensed provider is selected, add its API adapter as a separate module and map its fields into this archive contract.

## Surprise definitions
- `surprise = actual - consensus` for series where higher values are economically higher.
- For unemployment and other inverse-sign indicators, preserve the raw surprise and add an explicit economic interpretation mapping in a later model layer.
- Above/below consensus frequencies are descriptive historical base rates only.
- Do not call these frequencies calibrated probabilities. Event-specific probabilities require sufficient timestamped samples, conditional features, out-of-sample calibration and reliability testing.

## PostgreSQL
Apply `database/migrations/001_macro_consensus.sql` to a PostgreSQL database before enabling persistent ingestion. The migration stores events, consensus snapshots, releases, revisions and an audit trail of calculated surprises. Application validation must enforce that consensus capture precedes the release.

## Current implementation
The worker validates archive records, matches actuals by series and observation period, computes historical surprise diagnostics and reports insufficient history explicitly. The archive starts empty by design.
