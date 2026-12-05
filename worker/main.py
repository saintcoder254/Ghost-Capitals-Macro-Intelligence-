from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()
OUT = Path(os.getenv("SNAPSHOT_PATH", "data/snapshot.json"))
FRED_KEY = os.getenv("FRED_API_KEY", "").strip()
FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"
TIMEOUT = httpx.Timeout(25.0)

# FRED series are observations, not a real-time economic calendar.
# Keep the series list explicit and the interpretation deliberately conservative.
SERIES = {
    "DGS10": ("10Y Treasury yield", "rates", "percent"),
    "DFII10": ("10Y TIPS real yield", "real_rates", "percent"),
    "DTWEXBGS": ("Broad trade-weighted USD index", "usd", "index"),
    "DEXUSEU": ("USD per EUR", "fx", "rate"),
    "DEXJPUS": ("JPY per USD", "fx", "rate"),
    "DCOILWTICO": ("WTI crude oil", "energy", "usd_per_barrel"),
    "VIXCLS": ("VIX volatility index", "risk", "index"),
    "CPIAUCSL": ("CPI index", "inflation", "index"),
    "CPILFESL": ("Core CPI index", "inflation", "index"),
    "PCEPI": ("PCE price index", "inflation", "index"),
    "PCEPILFE": ("Core PCE price index", "inflation", "index"),
    "PAYEMS": ("Nonfarm payrolls", "employment", "thousands"),
    "UNRATE": ("Unemployment rate", "employment", "percent"),
    "FEDFUNDS": ("Effective federal funds rate", "policy", "percent"),
}

OFFICIAL_PAGES = [
    {"id": "bls_calendar", "name": "BLS release calendar", "url": "https://www.bls.gov/schedule/news_release/"},
    {"id": "bea_calendar", "name": "BEA release schedule", "url": "https://www.bea.gov/news/schedule"},
    {"id": "fed_calendar", "name": "Federal Reserve calendar", "url": "https://www.federalreserve.gov/newsevents/calendar.htm"},
    {"id": "treasury", "name": "US Treasury announcements", "url": "https://home.treasury.gov/news/press-releases"},
]

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

async def fetch_fred_series(client: httpx.AsyncClient, series_id: str, meta: tuple[str, str, str]) -> dict[str, Any]:
    label, category, unit = meta
    params = {
        "series_id": series_id,
        "api_key": FRED_KEY,
        "file_type": "json",
        "sort_order": "desc",
        "limit": 3,
    }
    try:
        response = await client.get(FRED_BASE, params=params)
        response.raise_for_status()
        payload = response.json()
        observations = [
            {"date": row.get("date"), "value": None if row.get("value") in (".", None) else float(row["value"])}
            for row in payload.get("observations", [])
            if row.get("value") not in (".", None)
        ]
        latest = observations[0] if observations else None
        previous = observations[1] if len(observations) > 1 else None
        change = None
        if latest and previous:
            change = round(latest["value"] - previous["value"], 6)
        return {
            "series_id": series_id, "name": label, "category": category, "unit": unit,
            "latest": latest, "previous": previous, "change": change,
            "source": "Federal Reserve Bank of St. Louis FRED",
            "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
            "retrieved_at": now_iso(), "status": "ok" if latest else "empty",
        }
    except Exception as exc:
        return {
            "series_id": series_id, "name": label, "category": category, "unit": unit,
            "source": "Federal Reserve Bank of St. Louis FRED",
            "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
            "retrieved_at": now_iso(), "status": "error", "error": str(exc),
        }

async def check_page(client: httpx.AsyncClient, source: dict[str, str]) -> dict[str, Any]:
    try:
        response = await client.get(source["url"], follow_redirects=True)
        return {
            **source, "http_status": response.status_code,
            "checked_at": now_iso(), "reachable": response.is_success,
            "note": "Reachability only; this page is not parsed into calendar events.",
        }
    except Exception as exc:
        return {**source, "checked_at": now_iso(), "reachable": False, "error": str(exc)}

def assess_macro_bias(market_data: list[dict[str, Any]]) -> dict[str, Any]:
    """Transparent directional heuristic; never an entry signal or calibrated probability."""
    by_id = {item["series_id"]: item for item in market_data if item.get("status") == "ok"}
    required = ["DGS10", "DFII10", "DTWEXBGS"]
    if not all(key in by_id and by_id[key].get("change") is not None for key in required):
        return {
            "bias": "UNASSESSED", "score": None, "confidence": None,
            "reason": "Insufficient current rate, real-yield and USD observations.",
            "method": "No directional score is published without all three core series.",
        }

    # Daily change in nominal/real yields and broad USD index.
    # Rising real yields and USD are treated as headwinds for gold; falling values as tailwinds.
    real = by_id["DFII10"]["change"]
    usd = by_id["DTWEXBGS"]["change"]
    nominal = by_id["DGS10"]["change"]
    score = 0
    score += -1 if real > 0 else (1 if real < 0 else 0)
    score += -1 if usd > 0 else (1 if usd < 0 else 0)
    score += -1 if nominal > 0 else (1 if nominal < 0 else 0)
    bias = "GOLD_BULLISH" if score >= 2 else "GOLD_BEARISH" if score <= -2 else "MIXED"
    return {
        "bias": bias, "score": score, "confidence": None,
        "reason": "Rule-based daily change in 10Y real yield, broad USD and 10Y nominal yield.",
        "inputs": {"DGS10_change": nominal, "DFII10_change": real, "DTWEXBGS_change": usd},
        "method": "Uncalibrated directional heuristic. Not a probability, forecast or trade entry.",
    }

async def run() -> dict[str, Any]:
    async with httpx.AsyncClient(
        timeout=TIMEOUT,
        headers={"User-Agent": "GhostCapitalsMacroIntelligence/0.2 (+research dashboard)"},
    ) as client:
        page_checks = await asyncio.gather(*(check_page(client, item) for item in OFFICIAL_PAGES))
        if FRED_KEY:
            market_data = await asyncio.gather(
                *(fetch_fred_series(client, sid, meta) for sid, meta in SERIES.items())
            )
        else:
            market_data = []

    assessment = assess_macro_bias(market_data)
    snapshot = {
        "schema_version": "0.2",
        "status": "LIVE_DATA" if market_data else "WAITING_FOR_FRED_API_KEY",
        "generated_at": now_iso(),
        "timezone": "Africa/Nairobi",
        "gold_bias": assessment["bias"],
        "confidence": None,
        "assessment": assessment,
        "events": [],
        "updates": [],
        "market_data": market_data,
        "source_checks": page_checks,
        "coverage": {
            "fred_series_requested": len(SERIES),
            "fred_series_received": sum(1 for row in market_data if row.get("status") == "ok"),
            "calendar_events_parsed": 0,
            "news_items_ingested": 0,
        },
        "integrity_note": (
            "FRED observations provide macro context, not a release calendar or consensus feed. "
            "No event forecast, consensus surprise probability, or calibrated confidence is generated. "
            "Macro bias is not an entry signal; require HTF liquidity and Trap Model confirmation."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(json.dumps(snapshot, indent=2))
    return snapshot

if __name__ == "__main__":
    asyncio.run(run())
