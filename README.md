# Ghost Capitals Macro Intelligence

A macro research and alerting platform for XAUUSD. The system separates verified economic facts, forecasts, market pricing and social commentary, then translates the evidence into a transparent gold macro-bias assessment.

## Architecture
- **Dashboard/API:** Next.js (Vercel-compatible)
- **Scanner:** Python worker, scheduled hourly by GitHub Actions initially
- **Storage:** PostgreSQL (Neon/Supabase compatible); SQLite for local development
- **Sources:** Official BLS, BEA, Federal Reserve, US Treasury, FRED and ISM sources first; licensed market/news/social APIs through adapters
- **Execution:** Advisory only. No broker credentials or automatic order placement.

## Repository layout
- `app/`: dashboard UI
- `worker/`: scheduled ingestion, event processing and scoring
- `config/`: event taxonomy and source registry
- `.github/workflows/`: scheduled scanner
- `docs/`: methodology, deployment and security

## Quick start
1. Copy `.env.example` to `.env` and configure credentials.
2. Install Python dependencies: `pip install -r worker/requirements.txt`.
3. Run one scan: `python -m worker.main`.
4. For the dashboard, install Node.js dependencies and run `npm run dev`.

The initial scanner uses public official-source endpoints where possible. Some sources require API keys or licensed access. Social platforms are not scraped in violation of their terms; connect approved APIs and treat social posts as unverified sentiment until corroborated.

## Forecast integrity
Every forecast must be timestamped and stored before the release. Actuals, consensus, revisions and post-release reactions are stored separately to prevent look-ahead bias. Confidence is calibrated from historical out-of-sample performance; it is not an arbitrary certainty percentage.

## Deployment
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Add secrets in GitHub Actions and Vercel settings, never commit secrets.