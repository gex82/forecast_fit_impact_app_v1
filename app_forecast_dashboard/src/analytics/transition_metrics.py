from __future__ import annotations

from typing import Dict, Optional

import polars as pl

from ..utils.helpers import safe_div


def calculate_china_dependence(products: pl.DataFrame) -> float:
    if products.is_empty() or "source_country" not in products.columns:
        return 0.0
    total = products.height
    if total == 0:
        return 0.0
    cn = products.filter(pl.col("source_country") == "CN").height
    return cn / total


def calculate_transition_dependence(transition: pl.DataFrame) -> Dict[str, float]:
    if transition.is_empty():
        return {"pre": 0.0, "post": 0.0}
    pre = transition.filter(pl.col("pre_source_country") == "CN").height
    post = transition.filter(pl.col("post_source_country") == "CN").height
    total = transition.height or 1
    return {"pre": pre / total, "post": post / total}


def calculate_lead_time_reduction(transition: pl.DataFrame) -> float:
    if transition.is_empty():
        return 0.0
    if "pre_lead_time_days" not in transition.columns or "post_lead_time_days" not in transition.columns:
        return 0.0
    diff = (pl.col("pre_lead_time_days") - pl.col("post_lead_time_days")).mean()
    return transition.select(diff).item() or 0.0


def calculate_transition_cost(transition: pl.DataFrame) -> float:
    if transition.is_empty() or "transition_cost" not in transition.columns:
        return 0.0
    return transition.select(pl.col("transition_cost").sum()).item() or 0.0


def calculate_service_improvement(transition: pl.DataFrame) -> float:
    if transition.is_empty():
        return 0.0
    if "pre_service_level" in transition.columns and "post_service_level" in transition.columns:
        diff = (pl.col("post_service_level") - pl.col("pre_service_level")).mean()
        return transition.select(diff).item() or 0.0
    return 0.0


def lead_time_distribution(transition: pl.DataFrame) -> pl.DataFrame:
    if transition.is_empty() or "pre_lead_time_days" not in transition.columns:
        return pl.DataFrame()
    cols = [c for c in ["pre_lead_time_days", "post_lead_time_days"] if c in transition.columns]
    return transition.select(cols)


def transition_status_counts(transition: pl.DataFrame) -> pl.DataFrame:
    if transition.is_empty() or "transition_status" not in transition.columns:
        return pl.DataFrame()
    return transition.group_by("transition_status").agg(pl.count().alias("count"))
