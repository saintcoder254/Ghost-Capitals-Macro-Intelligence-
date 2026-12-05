from __future__ import annotations

import asyncio
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import feedparser
import httpx
from dotenv import load_dotenv
from worker.forecasting import build_baseline_forecasts
from worker.consensus import build_surprise_diagnostics, load_consensus_archive

load_dotenv()
OUT = Path(os.getenv("SNAPSHOT_PATH", "data/snapshot.json"))
FRED_KEY = os.getenv("FRED_API_KEY", "").strip()
FRED_API = "https://api.stlouisfed.org/fred"
TIMEOUT = httpx.Timeout(25.0)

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

RELEASE_TERMS = (
    "consumer price", "producer price", "employment situation", "personal income",
    "personal consumption expenditures", "gross domestic product", "fomc",
    "industrial production", "retail trade", "retail sales", "job openings",
    "unemployment", "durable goods", "trade in goods", "international trade",
    "employment cost", "pce",
)
NEWS_FEEDS = [
    {"id": "fed_press", "name": "Federal Reserve press releases", "url": "https://www.federalreserve.gov/feeds/press_all.xml"},
    {"id": "bls_news", "name": "BLS latest releases", "url": "https://www.bls.gov/feed/bls_latest.rss"},
]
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
    params = {"series_id": series_id, "api_key": FRED_KEY, "file_type": "json", "sort_order": "desc", "limit": 48}
    try:
        response = await client.get(f"{FRED_API}/series/observations", params=params)
        response.raise_for_status()
        rows = response.json().get("observations", [])
        observations = [{"date": x.get("date"), "value": float(x["value"])} for x in rows if x.get("value") not in (".", None)]
        latest = observations[0] if observations else None
        previous = observations[1] if len(observations) > 1 else None
        change = round(latest["value"] - previous["value"], 6) if latest and previous else None
        return {"series_id": series_id, "name": label, "category": category, "unit": unit,
                "latest": latest, "previous": previous, "change": change, "history": list(reversed(observations)),
                "source": "Federal Reserve Bank of St. Louis FRED",
                "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
                "retrieved_at": now_iso(), "status": "ok" if latest else "empty"}
    except Exception as exc:
        return {"series_id": series_id, "name": label, "category": category, "unit": unit,
                "source": "Federal Reserve Bank of St. Louis FRED",
                "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
                "retrieved_at": now_iso(), "status": "error", "error": str(exc)}

async def fetch_release_calendar(client: httpx.AsyncClient) -> dict[str, Any]:
    """Use FRED's official release directory and release-date API; no dates are fabricated."""
    if not FRED_KEY:
        return {"events": [], "status": "no_api_key", "source": "FRED"}
    params = {"api_key": FRED_KEY, "file_type": "json", "limit": 1000, "sort_order": "asc"}
    try:
        releases_response, dates_response = await asyncio.gather(
            client.get(f"{FRED_API}/releases", params=params),
            client.get(f"{FRED_API}/releases/dates", params={**params, "include_release_dates_with_no_data": "true"}),
        )
        releases_response.raise_for_status()
        dates_response.raise_for_status()
        releases = {int(x["id"]): x["name"] for x in releases_response.json().get("releases", [])}
        today = date.today()
        horizon = today + timedelta(days=45)
        events = []
        for item in dates_response.json().get("release_dates", []):
            try:
                event_date = date.fromisoformat(item["date"])
                release_name = releases.get(int(item["release_id"]), f"FRED release {item['release_id']}")
            except (KeyError, TypeError, ValueError):
                continue
            if today <= event_date <= horizon and any(term in release_name.lower() for term in RELEASE_TERMS):
                events.append({
                    "id": f"fred-{item['release_id']}-{item['date']}",
                    "name": release_name,
                    "date": item["date"],
                    "timezone": "America/New_York",
                    "importance": "HIGH" if any(t in release_name.lower() for t in ("consumer price", "employment situation", "pce", "fomc", "producer price")) else "MEDIUM",
                    "status": "SCHEDULED_DATE",
                    "source": "Federal Reserve Bank of St. Louis FRED release calendar",
                    "source_url": "https://fred.stlouisfed.org/releases",
                    "date_only": True,
                    "note": "Date from FRED release schedule; release time and consensus not supplied by this endpoint.",
                })
        events.sort(key=lambda x: (x["date"], x["name"]))
        return {"events": events, "status": "ok", "source": "FRED", "retrieved_at": now_iso()}
    except Exception as exc:
        return {"events": [], "status": "error", "source": "FRED", "error": str(exc), "retrieved_at": now_iso()}

async def fetch_news_feed(client: httpx.AsyncClient, feed: dict[str, str]) -> dict[str, Any]:
    try:
        response = await client.get(feed["url"], follow_redirects=True)
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        entries = []
        for item in parsed.entries[:15]:
            title = str(getattr(item, "title", "")).strip()
            link = str(getattr(item, "link", "")).strip()
            if not title or not link:
                continue
            entries.append({
                "id": f'{feed["id"]}-{getattr(item, "id", link)}',
                "title": title, "source": feed["name"], "url": link,
                "published_at": str(getattr(item, "published", "")) or None,
                "classification": "OFFICIAL_SOURCE_UPDATE",
                "verification": "Official publisher feed; headline only, read source before interpreting market impact.",
            })
        return {"feed": feed["id"], "status": "ok", "items": entries, "retrieved_at": now_iso()}
    except Exception as exc:
        return {"feed": feed["id"], "status": "error", "items": [], "error": str(exc), "retrieved_at": now_iso()}

async def check_page(client: httpx.AsyncClient, source: dict[str, str]) -> dict[str, Any]:
    try:
        response = await client.get(source["url"], follow_redirects=True)
        return {**source, "http_status": response.status_code, "checked_at": now_iso(),
                "reachable": response.is_success, "note": "Reachability only; calendar events come from the FRED release-date API."}
    except Exception as exc:
        return {**source, "checked_at": now_iso(), "reachable": False, "error": str(exc)}

def assess_macro_bias(market_data: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {x["series_id"]: x for x in market_data if x.get("status") == "ok"}
    required = ["DGS10", "DFII10", "DTWEXBGS"]
    if not all(k in by_id and by_id[k].get("change") is not None for k in required):
        return {"bias": "UNASSESSED", "score": None, "confidence": None,
                "reason": "Insufficient current rate, real-yield and USD observations.",
                "method": "No directional score without all three core series."}
    real, usd, nominal = by_id["DFII10"]["change"], by_id["DTWEXBGS"]["change"], by_id["DGS10"]["change"]
    score = sum((-1 if x > 0 else 1 if x < 0 else 0) for x in (real, usd, nominal))
    bias = "GOLD_BULLISH" if score >= 2 else "GOLD_BEARISH" if score <= -2 else "MIXED"
    return {"bias": bias, "score": score, "confidence": None,
            "reason": "Rule-based daily change in 10Y real yield, broad USD and 10Y nominal yield.",
            "inputs": {"DGS10_change": nominal, "DFII10_change": real, "DTWEXBGS_change": usd},
            "method": "Uncalibrated directional heuristic. Not a probability, forecast or trade entry."}

async def run() -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": "GhostCapitalsMacroIntelligence/0.3"}) as client:
        page_checks, calendar, feeds = await asyncio.gather(
            asyncio.gather(*(check_page(client, x) for x in OFFICIAL_PAGES)),
            fetch_release_calendar(client),
            asyncio.gather(*(fetch_news_feed(client, x) for x in NEWS_FEEDS)),
        )
        market_data = await asyncio.gather(*(fetch_fred_series(client, sid, meta) for sid, meta in SERIES.items())) if FRED_KEY else []
    assessment = assess_macro_bias(market_data)
    events = calendar.get("events", [])
    manual_events_path = Path(os.getenv("MANUAL_EVENTS_PATH", "data/manual_calendar_events.json"))
    if manual_events_path.exists():
        try:
            manual_events = json.loads(manual_events_path.read_text(encoding="utf-8"))
            if isinstance(manual_events, list):
                events.extend(manual_events)
        except (json.JSONDecodeError, OSError):
            pass
    updates = [item for feed in feeds for item in feed.get("items", [])]
    snapshot = {
        "schema_version": "0.3", "status": "LIVE_DATA" if market_data else "WAITING_FOR_FRED_API_KEY",
        "generated_at": now_iso(), "timezone": "Africa/Nairobi",
        "gold_bias": assessment["bias"], "confidence": None, "assessment": assessment,
        "events": events, "calendar_status": calendar.get("status"),
        "calendar_error": calendar.get("error"), "updates": updates,
        "market_data": market_data, "source_checks": page_checks, "news_feed_checks": feeds,
        "coverage": {
            "fred_series_requested": len(SERIES),
            "fred_series_received": sum(1 for x in market_data if x.get("status") == "ok"),
            "calendar_events_parsed": len(events),
            "news_items_ingested": len(updates),
        },
        "forecasting": build_baseline_forecasts(market_data),
        "consensus": build_surprise_diagnostics(market_data, load_consensus_archive()),
        "integrity_note": (
            "Calendar dates are sourced from FRED release metadata; event times and consensus are not provided here. "
            "Official RSS headlines are not interpreted as trade signals. No event surprise forecast or calibrated confidence is generated. "
            "Macro bias is context only; require HTF liquidity and Trap Model confirmation."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(json.dumps(snapshot, indent=2))
    return snapshot

if __name__ == "__main__":
    asyncio.run(run())
