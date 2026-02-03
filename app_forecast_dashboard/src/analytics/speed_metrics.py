from __future__ import annotations

from typing import Dict, Optional

import polars as pl

from ..utils.config import DEFAULT_SLA_DAYS
from ..utils.helpers import pl_safe_mean


def _avg_days_between(df: pl.DataFrame, start_col: str, end_col: str) -> float:
    if start_col not in df.columns or end_col not in df.columns:
        return 0.0
    subset = df.filter(pl.col(start_col).is_not_null() & pl.col(end_col).is_not_null())
    if subset.is_empty():
        return 0.0
    diff_days = (pl.col(end_col) - pl.col(start_col)).dt.total_days()
    return subset.select(diff_days.mean()).item() or 0.0


def calculate_signal_latency(exceptions: pl.DataFrame) -> float:
    return _avg_days_between(exceptions, "signal_date", "created_date")


def calculate_decision_latency(exceptions: pl.DataFrame) -> float:
    return _avg_days_between(exceptions, "created_date", "decision_date")


def calculate_execution_latency(exceptions: pl.DataFrame) -> float:
    return _avg_days_between(exceptions, "decision_date", "resolution_date")


def calculate_total_latency(exceptions: pl.DataFrame) -> float:
    return _avg_days_between(exceptions, "signal_date", "resolution_date")


def calculate_sla_compliance(exceptions: pl.DataFrame, sla_days: Optional[int] = None, config: dict | None = None) -> float:
    if "resolution_date" not in exceptions.columns or "created_date" not in exceptions.columns:
        return 0.0
    if config:
        target_hours = (config.get("targets", {}) or {}).get("target_execution_latency_hours")
        if target_hours is not None:
            try:
                sla_days = float(target_hours) / 24
            except (TypeError, ValueError):
                pass
    sla_days = sla_days or DEFAULT_SLA_DAYS
    resolved = exceptions.filter(pl.col("resolution_date").is_not_null())
    if resolved.is_empty():
        return 0.0
    if "sla_target_days" in resolved.columns:
        sla = pl.when(pl.col("sla_target_days").is_not_null()).then(pl.col("sla_target_days")).otherwise(sla_days)
    else:
        sla = pl.lit(sla_days)
    diff_days = (pl.col("resolution_date") - pl.col("created_date")).dt.total_days()
    within = (diff_days <= sla).cast(pl.Int8)
    return resolved.select(within.mean()).item() or 0.0


def exception_volume_trend(exceptions: pl.DataFrame) -> pl.DataFrame:
    if "created_date" not in exceptions.columns:
        return pl.DataFrame()
    return (
        exceptions.group_by("created_date")
        .agg(pl.count().alias("exception_count"))
        .sort("created_date")
    )


def latency_funnel(exceptions: pl.DataFrame) -> Dict[str, float]:
    return {
        "signal": calculate_signal_latency(exceptions),
        "decision": calculate_decision_latency(exceptions),
        "execution": calculate_execution_latency(exceptions),
    }


def action_roi_scatter(exceptions: pl.DataFrame) -> pl.DataFrame:
    if exceptions.is_empty():
        return pl.DataFrame()
    cols = [c for c in ["impact_value", "resolution_date", "created_date"] if c in exceptions.columns]
    if len(cols) < 3:
        return pl.DataFrame()
    return exceptions.select(
        pl.col("impact_value").alias("value"),
        (pl.col("resolution_date") - pl.col("created_date")).dt.total_days().alias("days_to_resolve"),
    )
