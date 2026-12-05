# Deployment

## Current implementation stage
The repository now includes a Next.js dashboard and a Python FRED ingestion worker. The worker retrieves selected macro and market-context series when a FRED API key is configured. It also checks official BLS, BEA, Federal Reserve and Treasury pages for reachability. It does not yet parse event calendars or ingest consensus/news.

## GitHub Actions worker
1. In the repository, open Settings → Secrets and variables → Actions.
2. Add a repository secret named `FRED_API_KEY`.
3. Ensure Actions is enabled and workflow permissions allow read/write access to repository contents.
4. Open Actions → Macro Intelligence Scan → Run workflow.
5. Check the run logs and the committed `data/snapshot.json`. The workflow is also scheduled hourly, subject to GitHub scheduling delays.

If the key is absent, the scanner intentionally publishes WAITING_FOR_FRED_API_KEY and does not invent a macro bias.

## Vercel dashboard
1. Import `saintcoder254/Ghost-Capitals-Macro-Intelligence-` into Vercel.
2. Select Next.js and set the repository root as the project root.
3. Deploy. The dashboard reads the latest committed snapshot as a fallback.
4. Connect a separate API through `MACRO_API_URL` when the persistent backend is implemented.

## Production services still required
- PostgreSQL for historical observations, events, forecasts and audit records.
- Persistent worker/API service for reliable ingestion and query endpoints.
- Event-calendar parsers and release adapters for BLS, BEA, Federal Reserve and other official providers.
- Consensus provider and forecast archive for pre-release surprise modelling.
- Licensed news/geopolitical data and approved social APIs.
- Telegram notification adapter, authentication, rate limiting and observability.

## Security and model integrity
Never commit API keys, database passwords, broker credentials or social tokens. Store secrets in deployment environment settings and rotate any exposed credential. Every forecast must be timestamped with its pre-release input snapshot. Keep consensus, estimate, actual, revisions and market reaction separate. Calibrate probabilities only against out-of-sample history. Social posts remain unverified until corroborated. Macro bias is contextual research, not an executable trade signal.
