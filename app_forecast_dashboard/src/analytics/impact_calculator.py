from __future__ import annotations

from typing import Dict, Optional

import polars as pl

from ..utils.config import DEFAULT_CARRY_RATE, DEFAULT_MARGIN_PCT
from ..utils.helpers import pl_safe_sum, safe_div


def calculate_over_forecast_cost(
    df: pl.DataFrame,
    carry_rate: float = DEFAULT_CARRY_RATE,
    default_unit_cost: float = 1.0,
    config: dict | None = None,
) -> float:
    if df.is_empty():
        return 0.0
    if "error_qty" not in df.columns:
        return 0.0
    impact_cfg = (config or {}).get("impact", {})
    carry_rate = float(impact_cfg.get("carrying_cost_pct_week", carry_rate))
    markdown_pct = float(impact_cfg.get("markdown_cost_pct", 0.0))
    unit_cost = pl.when(pl.col("unit_cost").is_not_null()).then(pl.col("unit_cost")).otherwise(default_unit_cost)
    over_qty = pl.when(pl.col("error_qty") > 0).then(pl.col("error_qty")).otherwise(0.0)
    cost = df.select((over_qty * unit_cost * (carry_rate + markdown_pct)).sum()).item()
    return float(cost or 0.0)


def calculate_under_forecast_cost(
    df: pl.DataFrame,
    default_margin_pct: float = DEFAULT_MARGIN_PCT,
    default_unit_price: float = 1.0,
    config: dict | None = None,
) -> float:
    if df.is_empty():
        return 0.0
    if "error_qty" not in df.columns:
        return 0.0
    impact_cfg = (config or {}).get("impact", {})
    lost_margin_mult = float(impact_cfg.get("lost_margin_multiplier", 1.0))
    expedite_premium_pct = float(impact_cfg.get("expedite_premium_pct", 0.0))
    lost_sales_factor = float(impact_cfg.get("service_lost_sales_factor", 1.0))
    margin_pct = pl.when(pl.col("margin_pct").is_not_null()).then(pl.col("margin_pct")).otherwise(default_margin_pct)
    unit_price = pl.when(pl.col("unit_price").is_not_null()).then(pl.col("unit_price")).otherwise(default_unit_price)
    unit_cost = pl.when(pl.col("unit_cost").is_not_null()).then(pl.col("unit_cost")).otherwise(1.0)
    margin_per_unit = unit_price * margin_pct
    under_qty = pl.when(pl.col("error_qty") < 0).then(-pl.col("error_qty")).otherwise(0.0)
    lost_margin = under_qty * margin_per_unit * lost_margin_mult * lost_sales_factor
    expedite_cost = under_qty * unit_cost * expedite_premium_pct
    cost = df.select((lost_margin + expedite_cost).sum()).item()
    return float(cost or 0.0)


def calculate_total_error_cost(df: pl.DataFrame, config: dict | None = None) -> float:
    return calculate_over_forecast_cost(df, config=config) + calculate_under_forecast_cost(df, config=config)


def calculate_value_potential(current_cost: float, target_cost: float) -> float:
    return max(current_cost - target_cost, 0.0)


def impact_by_category(df: pl.DataFrame, config: dict | None = None) -> pl.DataFrame:
    if df.is_empty() or "category" not in df.columns:
        return pl.DataFrame()
    impact_cfg = (config or {}).get("impact", {})
    carry_rate = float(impact_cfg.get("carrying_cost_pct_week", DEFAULT_CARRY_RATE))
    markdown_pct = float(impact_cfg.get("markdown_cost_pct", 0.0))
    lost_margin_mult = float(impact_cfg.get("lost_margin_multiplier", 1.0))
    expedite_premium_pct = float(impact_cfg.get("expedite_premium_pct", 0.0))
    lost_sales_factor = float(impact_cfg.get("service_lost_sales_factor", 1.0))
    unit_cost = pl.when(pl.col("unit_cost").is_not_null()).then(pl.col("unit_cost")).otherwise(1.0)
    margin_pct = pl.when(pl.col("margin_pct").is_not_null()).then(pl.col("margin_pct")).otherwise(DEFAULT_MARGIN_PCT)
    unit_price = pl.when(pl.col("unit_price").is_not_null()).then(pl.col("unit_price")).otherwise(1.0)
    margin_per_unit = unit_price * margin_pct
    over_qty = pl.when(pl.col("error_qty") > 0).then(pl.col("error_qty")).otherwise(0.0)
    under_qty = pl.when(pl.col("error_qty") < 0).then(-pl.col("error_qty")).otherwise(0.0)
    return (
        df.group_by("category")
        .agg(
            (over_qty * unit_cost * (carry_rate + markdown_pct)).sum().alias("over_cost"),
            ((under_qty * margin_per_unit * lost_margin_mult * lost_sales_factor) + (under_qty * unit_cost * expedite_premium_pct))
            .sum()
            .alias("under_cost"),
        )
        .with_columns((pl.col("over_cost") + pl.col("under_cost")).alias("total_cost"))
        .sort("total_cost", descending=True)
    )


def reconcile_leakage(df: pl.DataFrame) -> Dict[str, float]:
    if df.is_empty():
        return {"top_down": 0.0, "bottom_up": 0.0, "leakage": 0.0}
    top_down = pl_safe_sum(df.get_column("abs_error_qty"))
    bottom_up = pl_safe_sum(df.get_column("error_qty")).__abs__()
    leakage = max(top_down - bottom_up, 0.0)
    return {"top_down": float(top_down), "bottom_up": float(bottom_up), "leakage": float(leakage)}
