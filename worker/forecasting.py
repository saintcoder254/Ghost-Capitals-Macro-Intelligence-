"""Transparent baseline forecasts for macro series.

These are forecasts of the next published data value, NOT market-consensus
estimates and NOT probabilities of an upside/downside surprise.
"""
from __future__ import annotations

from math import sqrt
from statistics import mean, median
from typing import Any


TARGETS = {
    "CPIAUCSL": "Headline CPI index",
    "CPILFESL": "Core CPI index",
    "PCEPI": "PCE price index",
    "PCEPILFE": "Core PCE price index",
    "PAYEMS": "Nonfarm payrolls level (thousands)",
    "UNRATE": "Unemployment rate (percent)",
}


def _forecast_next(values: list[float], window: int = 3) -> float:
    """Last value plus a clipped mean of the most recent first differences."""
    if len(values) < 5:
        raise ValueError("At least five observations are required")
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    recent = changes[-window:]
    centre = median(recent)
    # Limit influence of a single extreme recent change.
    limit = 3 * max(abs(centre), 1e-9)
    clipped = [max(-limit, min(x, limit)) for x in recent]
    return values[-1] + mean(clipped)


def _walk_forward(values: list[float], minimum_train: int = 12, max_steps: int = 12) -> dict[str, Any]:
    errors: list[float] = []
    directional_hits = 0
    directional_total = 0
    start = max(minimum_train, len(values) - max_steps)
    for split in range(start, len(values)):
        train = values[:split]
        actual = values[split]
        predicted = _forecast_next(train)
        error = actual - predicted
        errors.append(error)
        if len(train) >= 2 and actual != train[-1]:
            directional_total += 1
            if (actual - train[-1]) * (predicted - train[-1]) > 0:
                directional_hits += 1
    abs_errors = [abs(x) for x in errors]
    return {
        "test_observations": len(errors),
        "mae": round(mean(abs_errors), 6) if errors else None,
        "rmse": round(sqrt(mean([x * x for x in errors])), 6) if errors else None,
        "directional_accuracy_pct": round(100 * directional_hits / directional_total, 1) if directional_total else None,
        "error_q10": round(sorted(errors)[max(0, int(0.10 * (len(errors) - 1)))], 6) if errors else None,
        "error_q90": round(sorted(errors)[min(len(errors) - 1, int(0.90 * (len(errors) - 1)))], 6) if errors else None,
        "method": "Expanding-window chronological backtest; no random shuffle.",
    }


def build_baseline_forecasts(market_data: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {row.get("series_id"): row for row in market_data}
    forecasts = []
    for series_id, label in TARGETS.items():
        row = by_id.get(series_id, {})
        history = row.get("history") or []
        values = [float(x["value"]) for x in history if x.get("value") is not None]
        dates = [x["date"] for x in history if x.get("value") is not None]
        if len(values) < 18:
            forecasts.append({
                "series_id": series_id, "name": label, "status": "INSUFFICIENT_HISTORY",
                "observations": len(values), "forecast": None,
            })
            continue
        predicted = _forecast_next(values)
        backtest = _walk_forward(values)
        q10, q90 = backtest["error_q10"], backtest["error_q90"]
        forecasts.append({
            "series_id": series_id, "name": label, "status": "BASELINE_ONLY",
            "last_observation_date": dates[-1], "last_observation": values[-1],
            "forecast_next_value": round(predicted, 6),
            "empirical_error_band": {
                "lower": round(predicted + q10, 6) if q10 is not None else None,
                "upper": round(predicted + q90, 6) if q90 is not None else None,
                "coverage_claim": None,
                "note": "Historical walk-forward error quantiles; not a statistically calibrated prediction interval.",
            },
            "backtest": backtest,
            "observations": len(values),
            "model": "Last value plus clipped mean of latest three changes",
            "limitations": [
                "Forecasts the next data value, not the market consensus.",
                "Does not estimate release surprise probabilities.",
                "Short history and revisions can distort results.",
            ],
        })
    return {
        "status": "BASELINE_RESEARCH_ONLY",
        "generated_for": "XAUUSD macro context",
        "forecasts": forecasts,
        "consensus_surprise_model": {
            "status": "BLOCKED_NO_CONSENSUS_ARCHIVE",
            "reason": "No licensed timestamped consensus history is connected. Do not substitute model forecasts for economist consensus.",
            "surprise_probabilities": None,
            "calibrated_confidence": None,
        },
    }
