import { readFile } from "node:fs/promises";
import path from "node:path";

type Observation = { date: string; value: number } | null;
type MarketDatum = {
  series_id: string; name: string; category: string; unit: string;
  latest?: Observation; previous?: Observation; change?: number;
  source: string; source_url: string; status: string; error?: string;
};
type Snapshot = {
  status: string; generated_at?: string; gold_bias?: string; confidence?: number | null;
  events?: { name: string; date?: string; importance?: string; status?: string }[];
  updates?: { title: string; source: string; published_at?: string; classification: string }[];
  market_data?: MarketDatum[];
  assessment?: { reason?: string; method?: string; score?: number | null };
  coverage?: { fred_series_requested?: number; fred_series_received?: number; calendar_events_parsed?: number; news_items_ingested?: number };
  integrity_note?: string;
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
  return <main className="shell">
    <header className="top">
      <div><div className="eyebrow">GHOST CAPITALS / RESEARCH SYSTEM</div><h1>Macro Intelligence</h1><p>Evidence-led macro context for XAUUSD</p></div>
      <span className="status">{data.status ?? "NO SNAPSHOT"}</span>
    </header>
    <section className="hero">
      <div><div className="eyebrow">CURRENT MACRO ASSESSMENT</div><div className="bias">{data.gold_bias ?? "UNASSESSED"}</div>
        <p>{data.assessment?.reason ?? "Directional bias is withheld until the required macro observations are available."}</p></div>
      <div className="metric"><span>Calibrated confidence</span><strong>{data.confidence == null ? "N/A" : `${data.confidence}%`}</strong><small>No calibrated model confidence published yet</small></div>
    </section>
    <div className="grid">
      <Panel title="Macro market observations">
        {rows.length ? <ul>{rows.map(row => <li key={row.series_id}>
          <b>{row.name}</b><span>{row.latest ? `${fmt(row.latest.value, row.unit)} · ${row.latest.date}` : row.status}</span>
          <small>{row.change == null ? "Change unavailable" : `Latest observation change: ${fmt(row.change, row.unit)}`} · <a href={row.source_url} target="_blank" rel="noreferrer">Source</a></small>
        </li>)}</ul> : <p className="muted">No FRED observations loaded. Add FRED_API_KEY to the worker environment and run the scanner.</p>}
      </Panel>
      <Panel title="Upcoming economic events">
        {data.events?.length ? <ul>{data.events.map((e,i)=><li key={i}><b>{e.name}</b><span>{e.date ?? "Time pending"} · {e.importance ?? "Unrated"}</span></li>)}</ul> : <p className="muted">Calendar ingestion is not implemented yet. Official calendar pages are currently checked for reachability only.</p>}
      </Panel>
      <Panel title="Source coverage">
        <p>FRED series: {data.coverage?.fred_series_received ?? 0} / {data.coverage?.fred_series_requested ?? 0} received</p>
        <p>Parsed calendar events: {data.coverage?.calendar_events_parsed ?? 0}</p>
        <p>News items ingested: {data.coverage?.news_items_ingested ?? 0}</p>
      </Panel>
      <Panel title="Material intelligence updates">
        {data.updates?.length ? <ul>{data.updates.map((u,i)=><li key={i}><b>{u.title}</b><span>{u.source} · {u.classification}</span></li>)}</ul> : <p className="muted">No news intelligence feed connected.</p>}
      </Panel>
    </div>
    <Panel title="Trap Model execution bridge">
      <p>Macro bias → HTF liquidity objective → inducement → liquidity sweep → rejection/acceptance → BOS → risk-defined execution.</p>
      <p className="muted">Macro bias is context, never an entry trigger. Require independent price-structure confirmation.</p>
      {data.integrity_note && <p className="muted">{data.integrity_note}</p>}
    </Panel>
    <footer>Snapshot: {data.generated_at ?? "Not yet generated"} · Africa/Nairobi · Every published claim must retain source provenance.</footer>
  </main>;
}
