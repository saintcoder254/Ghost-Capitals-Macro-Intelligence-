import { readFile } from "node:fs/promises";
import path from "node:path";

type Observation = { date: string; value: number } | null;
type MarketDatum = {
  series_id: string; name: string; category: string; unit: string;
  latest?: Observation; previous?: Observation; change?: number;
  source: string; source_url: string; status: string; error?: string;
};
type EventItem = { id: string; name: string; date: string; timezone?: string; importance?: string; status?: string; source?: string; source_url?: string; date_only?: boolean; note?: string };
type UpdateItem = { id: string; title: string; source: string; url: string; published_at?: string | null; classification: string; verification?: string };
type Snapshot = {
  status: string; generated_at?: string; gold_bias?: string; confidence?: number | null;
  events?: EventItem[]; updates?: UpdateItem[]; market_data?: MarketDatum[];
  assessment?: { reason?: string; method?: string; score?: number | null };
  coverage?: { fred_series_requested?: number; fred_series_received?: number; calendar_events_parsed?: number; news_items_ingested?: number };
  consensus?: { status?: string; archive_records?: number; matched_actuals?: number; unmatched_actuals?: number; series?: { series_id: string; status: string; matched_releases?: number; positive_surprise_frequency?: number | null; negative_surprise_frequency?: number | null; mean_surprise?: number | null }[]; limitations?: string[] };
  integrity_note?: string;
  forecasting?: { status?: string; forecasts?: { series_id: string; name: string; status: string; forecast_next_value?: number; backtest?: { mae?: number | null; rmse?: number | null; directional_accuracy_pct?: number | null; test_observations?: number } }[]; consensus_surprise_model?: { status?: string; reason?: string } };
};

async function getSnapshot(): Promise<Snapshot> {
  const base = process.env.MACRO_API_URL;
  if (base) {
    try {
      const r = await fetch(base.replace(/\/$/, "") + "/v1/snapshot", { next: { revalidate: 300 } });
      if (r.ok) return await r.json();
    } catch {}
  }
  try {
    const raw = await readFile(path.join(process.cwd(), "data", "snapshot.json"), "utf8");
    return JSON.parse(raw) as Snapshot;
  } catch {
    return { status: "Backend not connected", gold_bias: "UNASSESSED", confidence: null, events: [], updates: [], market_data: [] };
  }
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="panel"><h2>{title}</h2>{children}</section>;
}
function fmt(value?: number, unit?: string) {
  if (value === undefined || value === null || Number.isNaN(value)) return "—";
  return `${value.toLocaleString(undefined, { maximumFractionDigits: 4 })}${unit === "percent" ? "%" : ""}`;
}

export default async function Home() {
  const data = await getSnapshot();
  const rows = data.market_data ?? [];
  const events = data.events ?? [];
  const updates = data.updates ?? [];
  return <main className="shell">
    <header className="top">
      <div><div className="eyebrow">GHOST CAPITALS / RESEARCH SYSTEM</div><h1>Macro Intelligence</h1><p>Evidence-led macro context and event monitoring for XAUUSD</p></div>
      <span className="status">{data.status ?? "NO SNAPSHOT"}</span>
    </header>
    <section className="hero">
      <div><div className="eyebrow">CURRENT MACRO ASSESSMENT</div><div className="bias">{data.gold_bias ?? "UNASSESSED"}</div>
        <p>{data.assessment?.reason ?? "Directional bias is withheld until the required macro observations are available."}</p></div>
      <div className="metric"><span>Calibrated confidence</span><strong>{data.confidence == null ? "N/A" : `${data.confidence}%`}</strong><small>Not published until validated out-of-sample</small></div>
    </section>
    <div className="grid">
      <Panel title="Upcoming high-impact economic releases">
        {events.length ? <ul>{events.map(e=><li key={e.id}>
          <b>{e.name}</b><span>{e.date} · {e.importance ?? "Unrated"} · {e.status ?? "Scheduled"}</span>
          <small>{e.date_only ? "Date confirmed; exact release time and consensus unavailable from this feed." : e.note}</small>
          {e.source_url && <small><a href={e.source_url} target="_blank" rel="noreferrer">Official schedule source</a></small>}
        </li>)}</ul> : <p className="muted">No qualifying future release dates were returned by the FRED calendar endpoint. This does not mean there are no upcoming releases.</p>}
      </Panel>
      <Panel title="Official macro intelligence updates">
        {updates.length ? <ul>{updates.map(u=><li key={u.id}>
          <b><a href={u.url} target="_blank" rel="noreferrer">{u.title}</a></b>
          <span>{u.source} · {u.classification}</span>
          <small>{u.published_at ?? "Publication timestamp unavailable"} · {u.verification}</small>
        </li>)}</ul> : <p className="muted">No official feed headlines retrieved in the latest scan.</p>}
      </Panel>
      <Panel title="Macro market observations">
        {rows.length ? <ul>{rows.map(row => <li key={row.series_id}>
          <b>{row.name}</b><span>{row.latest ? `${fmt(row.latest.value, row.unit)} · ${row.latest.date}` : row.status}</span>
          <small>{row.change == null ? "Change unavailable" : `Latest observation change: ${fmt(row.change, row.unit)}`} · <a href={row.source_url} target="_blank" rel="noreferrer">FRED source</a></small>
        </li>)}</ul> : <p className="muted">No FRED observations loaded. Check the FRED API secret and worker run.</p>}
      </Panel>
      <Panel title="Baseline macro forecasts">
        <p>Status: {data.forecasting?.status ?? "NOT ASSESSED"}</p>
        {data.forecasting?.forecasts?.length ? <ul>{data.forecasting.forecasts.map(item=><li key={item.series_id}>
          <b>{item.name}</b>
          <span>{item.status === "BASELINE_ONLY" ? "Next-value baseline: " + item.forecast_next_value : item.status}</span>
          <small>{item.backtest ? "Walk-forward MAE " + (item.backtest.mae ?? "—") + " · RMSE " + (item.backtest.rmse ?? "—") + " · Direction accuracy " + (item.backtest.directional_accuracy_pct ?? "—") + "% · " + item.backtest.test_observations + " tests" : "Insufficient history for validation"}</small>
        </li>)}</ul> : <p className="muted">Forecasts will appear after the next successful scan.</p>}
        <p className="muted">{data.forecasting?.consensus_surprise_model?.reason ?? "Consensus-surprise probabilities remain disabled until a timestamped consensus archive is connected."}</p>
      </Panel>
      <Panel title="Consensus and surprise archive">
        <p>Status: {data.consensus?.status ?? "NO ARCHIVE"}</p>
        <p>Archived records: {data.consensus?.archive_records ?? 0} · Matched actuals: {data.consensus?.matched_actuals ?? 0}</p>
        {data.consensus?.series?.length ? <ul>{data.consensus.series.map(item=><li key={item.series_id}>
          <b>{item.series_id}</b><span>{item.status} · {item.matched_releases ?? 0} matched releases</span>
          <small>{item.positive_surprise_frequency == null ? "Insufficient historical sample" : "Above-consensus frequency: " + (item.positive_surprise_frequency * 100).toFixed(1) + "% · Below: " + ((item.negative_surprise_frequency ?? 0) * 100).toFixed(1) + "%"}</small>
        </li>)}</ul> : <p className="muted">No timestamped consensus records have been imported. Surprise probabilities remain unavailable.</p>}
        <p className="muted">Historical frequencies are descriptive base rates, not event-specific forecasts.</p>
      </Panel>
      <Panel title="Source coverage">
        <p>FRED series: {data.coverage?.fred_series_received ?? 0} / {data.coverage?.fred_series_requested ?? 0} received</p>
        <p>Upcoming releases: {data.coverage?.calendar_events_parsed ?? 0}</p>
        <p>Official feed headlines: {data.coverage?.news_items_ingested ?? 0}</p>
      </Panel>
    </div>
    <Panel title="Ghost Capitals Trap Model execution bridge">
      <p>Macro bias → HTF liquidity objective → inducement → liquidity sweep → rejection/acceptance → BOS → risk-defined execution.</p>
      <p className="muted">Macro bias is context, never an entry trigger. Require independent price-structure confirmation.</p>
      {data.integrity_note && <p className="muted">{data.integrity_note}</p>}
    </Panel>
    <footer>Snapshot: {data.generated_at ?? "Not yet generated"} · Africa/Nairobi · Every published claim must retain source provenance.</footer>
  </main>;
}
