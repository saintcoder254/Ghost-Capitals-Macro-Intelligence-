from __future__ import annotations
import asyncio, json, os
from datetime import datetime, timezone
from pathlib import Path
import httpx
from dotenv import load_dotenv

load_dotenv()
OUT = Path(os.getenv("SNAPSHOT_PATH", "data/snapshot.json"))
TIMEOUT = httpx.Timeout(20.0)

SOURCES = [
    {"id":"bls_calendar", "name":"BLS release calendar", "url":"https://www.bls.gov/schedule/news_release/"},
    {"id":"bea", "name":"BEA news release schedule", "url":"https://www.bea.gov/news/schedule"},
    {"id":"fed", "name":"Federal Reserve calendar", "url":"https://www.federalreserve.gov/newsevents/calendar.htm"},
    {"id":"treasury", "name":"US Treasury announcements", "url":"https://home.treasury.gov/news/press-releases"},
]

async def check(client: httpx.AsyncClient, source: dict) -> dict:
    try:
        response = await client.get(source["url"], follow_redirects=True)
        return {"id":source["id"], "name":source["name"], "url":str(response.url),
                "http_status":response.status_code, "checked_at":datetime.now(timezone.utc).isoformat(),
                "reachable":response.is_success,
                "note":"Reachability check only; parse and validate structured release data before using it."}
    except Exception as exc:
        return {"id":source["id"], "name":source["name"], "url":source["url"],
                "checked_at":datetime.now(timezone.utc).isoformat(), "reachable":False,
                "error":str(exc)}

async def run() -> dict:
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent":"GhostCapitalsMacroIntel/0.1"}) as client:
        results = await asyncio.gather(*(check(client, s) for s in SOURCES))
    snapshot = {
        "status":"Scanner executed; source reachability checked",
        "generated_at":datetime.now(timezone.utc).isoformat(),
        "gold_bias":"UNASSESSED",
        "confidence":0,
        "events":[],
        "updates":[],
        "source_checks":results,
        "integrity_note":"No forecasts or directional bias are generated from source reachability alone."
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(json.dumps(snapshot, indent=2))
    return snapshot

if __name__ == "__main__":
    asyncio.run(run())
