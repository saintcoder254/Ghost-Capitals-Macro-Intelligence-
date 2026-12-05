-- Ghost Capitals Macro Intelligence: auditable consensus/release archive
-- PostgreSQL migration. All timestamps are stored as timestamptz (UTC).

CREATE TABLE IF NOT EXISTS macro_events (
  id BIGSERIAL PRIMARY KEY,
  provider TEXT NOT NULL,
  provider_event_id TEXT,
  event_name TEXT NOT NULL,
  series_id TEXT,
  observation_date DATE,
  scheduled_at TIMESTAMPTZ,
  timezone TEXT NOT NULL DEFAULT 'America/New_York',
  importance TEXT,
  source_url TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(provider, provider_event_id)
);

CREATE TABLE IF NOT EXISTS macro_consensus (
  id BIGSERIAL PRIMARY KEY,
  event_id BIGINT REFERENCES macro_events(id) ON DELETE SET NULL,
  series_id TEXT NOT NULL,
  observation_date DATE NOT NULL,
  consensus_value NUMERIC NOT NULL,
  unit TEXT NOT NULL,
  contributor_count INTEGER,
  source TEXT NOT NULL,
  source_url TEXT NOT NULL,
  captured_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (captured_at < COALESCE((SELECT scheduled_at FROM macro_events WHERE macro_events.id = event_id), captured_at + interval '1 second'))
);
CREATE INDEX IF NOT EXISTS idx_macro_consensus_series_period ON macro_consensus(series_id, observation_date);
CREATE INDEX IF NOT EXISTS idx_macro_consensus_captured ON macro_consensus(captured_at);

CREATE TABLE IF NOT EXISTS macro_releases (
  id BIGSERIAL PRIMARY KEY,
  event_id BIGINT REFERENCES macro_events(id) ON DELETE SET NULL,
  series_id TEXT NOT NULL,
  observation_date DATE NOT NULL,
  actual_value NUMERIC NOT NULL,
  previous_value NUMERIC,
  revised_previous_value NUMERIC,
  unit TEXT NOT NULL,
  source TEXT NOT NULL,
  source_url TEXT NOT NULL,
  released_at TIMESTAMPTZ NOT NULL,
  is_first_release BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(series_id, observation_date, released_at)
);
CREATE INDEX IF NOT EXISTS idx_macro_releases_series_period ON macro_releases(series_id, observation_date);

CREATE TABLE IF NOT EXISTS macro_surprise_audit (
  id BIGSERIAL PRIMARY KEY,
  release_id BIGINT NOT NULL REFERENCES macro_releases(id) ON DELETE CASCADE,
  consensus_id BIGINT NOT NULL REFERENCES macro_consensus(id) ON DELETE RESTRICT,
  surprise_value NUMERIC NOT NULL,
  surprise_direction TEXT NOT NULL CHECK (surprise_direction IN ('ABOVE', 'BELOW', 'INLINE')),
  computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(release_id, consensus_id)
);
