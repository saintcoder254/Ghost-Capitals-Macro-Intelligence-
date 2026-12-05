# Deployment

## Current implementation stage
This repository contains the initial dashboard shell, event taxonomy, official-source reachability scanner and hourly GitHub Actions workflow. It is a foundation, not yet a production-grade forecasting system.

## GitHub
1. Enable GitHub Actions for the repository.
2. Ensure Actions can write repository contents (Settings → Actions → General → Workflow permissions).
3. Run Actions → Macro Intelligence Scan → Run workflow to test.
4. Scheduled workflows run hourly, subject to GitHub Actions scheduling delays.

## Vercel
1. Import this repository into Vercel.
2. Framework preset: Next.js.
3. Set Root Directory to repository root.
4. Add `MACRO_API_URL` when a separately hosted API is deployed.
5. Deploy. The dashboard currently displays an unassessed state until an API snapshot is connected.

## Production services still required
- PostgreSQL (Neon or Supabase) for event, forecast, source and audit history.
- A persistent worker service (Render/Fly.io or equivalent) for reliable ingestion and processing.
- Approved provider credentials for market prices, news and social APIs.
- Calendar parsing adapters and official data release parsers.
- Authentication, rate limiting, observability and alert delivery.

## Security
Never commit API keys, broker credentials, database passwords or social-platform tokens. Store them as GitHub Actions Secrets and Vercel Environment Variables. Rotate any credential accidentally exposed.

## Forecasting safeguards
- Store every forecast with its creation timestamp and source data snapshot.
- Never train or score a forecast with post-release information.
- Store consensus, model estimate, actual, revision and market reaction separately.
- Calibrate confidence on out-of-sample historical data.
- Social sentiment must not be presented as representative without a documented sample and collection method.
- Macro bias is contextual research, not an executable trade signal.
