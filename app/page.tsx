import { readFile } from "node:fs/promises";\nimport path from "node:path";\n\ntype Snapshot = { status: string; generated_at?: string; gold_bias?: string; confidence?: number; events?: { name: string; date?: string; importance?: string; status?: string }[]; updates?: { title: string; source: string; published_at?: string; classification: string }[]; };

async function getSnapshot(): Promise<Snapshot> {
  const base = process.env.MACRO_API_URL;
  if (base) {
    try {
      const r = await fetch(base.replace(/\/$/, "") + "/v1/snapshot", { next: { revalidate: 300 } });
      if (r.ok) return await r.json();
    } catch {}
  }
  try {\n    const raw = await readFile(path.join(process.cwd(), "data", "snapshot.json"), "utf8");\n    return JSON.parse(raw) as Snapshot;\n  } catch {\n    return { status: "Backend not connected", gold_bias: "UNASSESSED", confidence: 0, events: [], updates: [] };\n  }
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="panel"><h2>{title}</h2>{children}</section>;
}

export default async function Home() {
  const data = await getSnapshot();
  return <main className="shell">
    <header className="top"><div><div className="eyebrow">GHOST CAPITALS / RESEARCH SYSTEM</div><h1>Macro Intelligence</h1><p>Evidence-led event forecasting for XAUUSD</p></div><span className="status">{data.status}</span></header>
    <section className="hero">
      <div><div className="eyebrow">CURRENT MACRO ASSESSMENT</div><div className="bias">{data.gold_bias ?? "UNASSESSED"}</div><p>Bias is withheld until current evidence is ingested and cross-checked.</p></div>
      <div className="metric"><span>Model confidence</span><strong>{data.confidence ?? 0}%</strong><small>Calibrated only after backtesting</small></div>
    </section>
    <div className="grid">
      <Panel title="Upcoming economic events">{data.events?.length ? <ul>{data.events.map((e,i)=><li key={i}><b>{e.name}</b><span>{e.date ?? "Time pending"} · {e.importance ?? "Unrated"}</span></li>)}</ul> : <p className="muted">No verified event feed connected yet. Configure calendar provider credentials.</p>}</Panel>
      <Panel title="Material intelligence updates">{data.updates?.length ? <ul>{data.updates.map((u,i)=><li key={i}><b>{u.title}</b><span>{u.source} · {u.classification}</span></li>)}</ul> : <p className="muted">No verified updates ingested yet. The dashboard will not invent news or social consensus.</p>}</Panel>
    </div>
    <Panel title="Execution bridge"><p>Macro context → HTF liquidity objective → inducement → liquidity sweep → rejection/acceptance → BOS → risk-defined execution.</p><p className="muted">Advisory only. A macro bias is not an entry signal. Wait for price confirmation and apply independent risk limits.</p></Panel>
    <footer>Last snapshot: {data.generated_at ?? "Not yet generated"} · Africa/Nairobi · Source provenance required for every published claim.</footer>
  </main>;
}