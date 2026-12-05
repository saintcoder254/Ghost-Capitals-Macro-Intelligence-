import { readFile } from "node:fs/promises";
import path from "node:path";
import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const file = path.join(process.cwd(), "data", "snapshot.json");
    const raw = await readFile(file, "utf8");
    return NextResponse.json(JSON.parse(raw), { headers: { "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json({
      status: "Scanner has not published a snapshot",
      generated_at: null,
      gold_bias: "UNASSESSED",
      confidence: 0,
      events: [],
      updates: [],
      source_checks: []
    }, { status: 200, headers: { "Cache-Control": "no-store" } });
  }
}