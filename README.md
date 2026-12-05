# Ghost Capitals Macro Intelligence

Macro research and alerting foundation for XAUUSD. The system separates official observations, release calendars, consensus, forecasts, market pricing and commentary. It does not place trades.

## Current implementation

- Next.js dashboard for macro assessment, source coverage and market observations.
- Python worker that retrieves selected FRED observations when `FRED_API_KEY` is configured.
- Source reachability checks for BLS, BEA, Federal Reserve and US Treasury pages.
- Conservative, transparent directional heuristic using 10Y nominal yields, 10Y TIPS real yields and the broad USD index.
- Explicit UNASSESSED state when required observations are unavailable.
- Trap Model bridge: macro context → HTF liquidity objective → inducement → sweep → rejection/acceptance → BOS → risk-defined execution.

## Important limitations

This is an initial live-data ingestion layer, not a complete forecasting platform. FRED series are macro observations and do not provide a complete upcoming-event calendar, market consensus, release surprise forecasts or geopolitical intelligence. Calendar pages are currently checked for reachability only. No calibrated confidence or event probabilities are published. The heuristic is not a trade signal.

## Run locally

1. Set `FRED_API_KEY` in the environment (obtain a key from FRED).
2. Install worker dependencies: `pip install -r worker/requirements.txt`.
3. Run the scanner: `python -m worker.main`.
4. Install Node dependencies and run `npm run dev` for the dashboard.

## Deployment architecture

- Dashboard: Vercel.
- Scheduled ingestion worker and persistent database: separate backend service (Render or equivalent).
- Secrets belong in deployment environment settings, never in Git.

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
