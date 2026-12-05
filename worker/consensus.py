"""Consensus archive validation and historical surprise diagnostics.

Consensus must be captured before the release and carry a source URL.
Actual values are matched to the same FRED observation period. This module
never substitutes model forecasts for economist consensus.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

ARCHIVE_PATH = Path(os.getenv("CONSENSUS_ARCHIVE_PATH", "data/consensus_archive.json"))


def load_consensus_archive(path: Path = ARCHIVE_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Consensus archive must be a JSON array")
    valid = []
    for row in payload:
        required = ("series_id", "observation_date", "release_date", "consensus_value", "unit", "captured_at", "source", "source_url")
        if not all(row.get(k) not in (None, "") for k in required):
            continue
        from datetime import datetime
        try:
            captured = datetime.fromisoformat(str(row["captured_at"]).replace("Z", "+00:00"))
            released = datetime.fromisoformat(str(row["release_date"]).replace("Z", "+00:00"))
        except ValueError:
            continue
        if captured.tzinfo is None or released.tzinfo is None or captured >= released:
            continue
        if row.get("actual_value") is not None and not row.get("actual_source_url"):
            continue
        valid.append(row)
    return valid


def build_surprise_diagnostics(
    market_data: list[dict[str, Any]],
    archive: list[dict[str, Any]],
    minimum_history: int = 20,
) -> dict[str, Any]:
    actuals: dict[tuple[str, str], float] = {}
    for series in market_data:
        for obs in series.get("history", []):
            if obs.get("date") and obs.get("value") is not None:
                actuals[(series["series_id"], obs["date"])] = float(obs["value"])

    by_series: dict[str, list[dict[str, Any]]] = {}
    unmatched = 0
    for record in archive:
        key = (record["series_id"], record["observation_date"])
        actual = record.get("actual_value")
        if actual is None:
            actual = actuals.get(key)
        if actual is None:
            unmatched += 1
            continue
        # Consensus records must have been captured before the scheduled release.
        if str(record["captured_at"]) >= str(record["release_date"]):
            continue
        surprise = float(actual) - float(record["consensus_value"])
        by_series.setdefault(record["series_id"], []).append({
            "observation_date": record["observation_date"],
            "surprise": surprise,
            "actual": float(actual),
            "consensus": float(record["consensus_value"]),
            "source": record["source"],
            "source_url": record["source_url"],
        })

    diagnostics = []
    for series_id, rows in sorted(by_series.items()):
        surprises = [x["surprise"] for x in rows]
        n = len(surprises)
        if n < minimum_history:
            diagnostics.append({
                "series_id": series_id, "status": "INSUFFICIENT_CONSENSUS_HISTORY",
                "matched_releases": n, "minimum_required": minimum_history,
                "positive_surprise_frequency": None, "negative_surprise_frequency": None,
                "mean_surprise": round(mean(surprises), 6) if surprises else None,
            })
            continue
        positive = sum(x > 0 for x in surprises)
        negative = sum(x < 0 for x in surprises)
        diagnostics.append({
            "series_id": series_id, "status": "HISTORICAL_BASE_RATES_ONLY",
            "matched_releases": n,
            "positive_surprise_frequency": round(positive / n, 4),
            "negative_surprise_frequency": round(negative / n, 4),
            "zero_surprise_frequency": round((n - positive - negative) / n, 4),
            "mean_surprise": round(mean(surprises), 6),
            "surprise_stddev": round(pstdev(surprises), 6),
            "method": "Empirical historical frequencies; not conditional forecasts or calibrated event probabilities.",
        })
    return {
        "status": "CONSENSUS_ARCHIVE_EMPTY" if not archive else "CONSENSUS_DIAGNOSTICS",
        "archive_records": len(archive),
        "matched_actuals": sum(len(x) for x in by_series.values()),
        "unmatched_actuals": unmatched,
        "minimum_history": minimum_history,
        "series": diagnostics,
        "next_event_probabilities": None,
        "limitations": [
            "Requires a licensed or otherwise authorised consensus source.",
            "Consensus must be timestamped before the release.",
            "FRED observation values may be revised; first-release actuals should be stored separately.",
            "Historical unconditional frequencies are not event-specific forecasts.",
        ],
    }
